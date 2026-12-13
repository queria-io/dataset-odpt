"""公共交通オープンデータセンター（ODPT）の GTFS と、デマンド交通の需要情報を、ファイルごとの Parquet にする。

- 一覧: ckan.odpt.org のデータセットの検索（形式 GTFS/GTFS-JP、ライセンス CC BY 4.0・CC0 1.0）。
  CKAN の API は公開されていないので、検索結果とデータセット・リソースのページの HTML を読む
- 各データセットのうち、いま有効なリソース（登録なしで取れる api-public.odpt.org の zip）を取得する
- 公開期間が明記された Pathways と Flex は、CC BY 4.0 を確認したリソースを指定して取得する
- 大会期間限定の Flex のデータセットに並ぶ、実際の利用実績（需要情報）の ZIP は demand に取り込む
- 期間の限定がない GTFS-Flex（形式 GTFS-Flex、CC BY 4.0）のデータセットは、通常のフィードと同じように取る
- 公共交通オープンデータ基本ライセンスとチャレンジ限定ライセンスのデータは、再配布できないので取り込まない

毎回まるごと取り直して表を作り直す。値はすべて文字列のまま書き、型は dbt で付ける。

書き出すもの（data/ の下）:
- feeds.parquet: フィードの一覧と取得したファイルの記録（1 行が 1 フィード）
- gtfs/<ファイル名>.parquet: GTFS の各ファイルの行。先頭に organization_id・feed_id
- demand/files.parquet・demand/rides.parquet: 需要情報のファイルの記録と、1 回の乗車ごとの行
"""

import csv
import html
import io
import logging
import re
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse
from zoneinfo import ZoneInfo

import pyarrow as pa
import pyarrow.parquet as pq
from shared.fetch import fetch, fetch_file

logger = logging.getLogger("pipelines")

CATALOG = "https://ckan.odpt.org"
USER_AGENT = "dataset-odpt (+https://github.com/queria-io/dataset-odpt)"
WORKERS = 4
# 再配布してよいライセンス。CKAN の license_id と、表に書く名前と URL
LICENSES = {
    "CC-BY-4.0": ("CC BY 4.0", "https://creativecommons.org/licenses/by/4.0/"),
    "CC0-1.0": ("CC0 1.0", "https://creativecommons.org/publicdomain/zero/1.0/"),
}
# 限定公開のリソースは、個別に確認したものだけを取り込む
LIMITED = "コンテスト期間限定"
# 需要情報を公開していない Flex のデータセット（今は無い）
NO_DEMAND: set[str] = set()
# https://challenge2026.odpt.org/ja/outline.html
CONTEST_AVAILABLE_THROUGH = "2027-03-12"
TOEI_PATHWAYS_RESOURCE = "b1019650-4cf5-4f2f-b2c6-87156825e365"
FLEX_RESOURCES = {
    "ai-hakuba-village-on-demand-taxi-fure-ai": "4855f681-13df-4c04-a2fb-01bb88bc8cb2",
    "ai-showa-village-ai-on-demand-bus-veggie-bus": "28d12673-25e9-48b7-a0b6-016c3d883189",
    "go-tamamura-town-on-demand-taxi-tama-go": "1f8d5a11-e552-4478-b31b-1f62114aa81b",
    "junpuzi_kawagoe_kawamaru": "7610617d-da9a-41b9-b8e2-5bed74165d84",
    "kinokawa-city-demand-shared-transportation-norinori-transportation": "3fec50ad-1efb-4f3b-be78-a29d80b70cf8",
    "miraishare_fukuchi_fukurubus": "6320a1b8-1324-4b3a-9163-e898cedfd463",
    "miraishare_maebashi_demand": "ede00c2b-a42d-4001-b331-14a7331d9ecd",
    "monet_annaka_ai_shinkotsu": "017be085-9b4f-4326-b8fb-c2db037c8cb8",
    "monet_goshogawara_goshokuru": "b63e45cf-74b4-4565-81eb-b6ca901af292",
    "monet_hirakawa_norassa": "4b8c4a00-2e51-401b-a354-073e7516fb57",
    "monet_tomioka_ai_taku": "a4973e1f-c87f-46c2-a725-94f9ac59102c",
    "munakata-city-on-demand-bus-knowroute": "ea7bb94f-d799-4eb8-a6f8-fc2570cf8935",
    "nextmobility_umi_knowroute": "0d11ca25-03ea-4cba-a4cd-b7693d2e1146",
    "sakai-city-on-demand-transportation-etaku": "eadc5894-9e6e-4403-a1db-51a1dc1bb375",
    "swat_hakuba_demand_taxi": "209cbce4-ddf3-4757-a32d-bdfc45e998d5",
}
REQUIRED_EXTENSION_MEMBERS = {
    "GTFS/GTFS-JP": {"pathways", "levels", "stops", "stop_times", "trips", "routes"},
    "GTFS-Flex": {"location_groups", "location_group_stops", "booking_rules", "stops", "stop_times", "trips", "routes"},
}

# 取り込む GTFS のファイルと列（GTFS と GTFS-JP の仕様にある列）。ここに無い列は読まない
COLUMNS = {
    "agency": ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang",
               "agency_phone", "agency_fare_url", "agency_email"],
    "stops": ["stop_id", "stop_code", "stop_name", "stop_desc", "stop_lat", "stop_lon", "zone_id",
              "stop_url", "location_type", "parent_station", "stop_timezone",
              "wheelchair_boarding", "platform_code", "tts_stop_name", "level_id"],
    "routes": ["route_id", "agency_id", "route_short_name", "route_long_name", "route_desc",
               "route_type", "route_url", "route_color", "route_text_color", "route_sort_order",
               "jp_parent_route_id"],
    "trips": ["route_id", "service_id", "trip_id", "trip_headsign", "trip_short_name",
              "direction_id", "block_id", "shape_id", "wheelchair_accessible", "bikes_allowed",
              "jp_trip_desc", "jp_trip_desc_symbol", "jp_office_id", "jp_pattern_id"],
    "stop_times": ["trip_id", "arrival_time", "departure_time", "stop_id", "stop_sequence",
                   "stop_headsign", "pickup_type", "drop_off_type", "shape_dist_traveled",
                   "timepoint", "location_group_id", "location_id", "start_pickup_drop_off_window",
                   "end_pickup_drop_off_window", "pickup_booking_rule_id", "drop_off_booking_rule_id",
                   "mean_duration_factor", "mean_duration_offset", "safe_duration_factor",
                   "safe_duration_offset"],
    "calendar": ["service_id", "monday", "tuesday", "wednesday", "thursday", "friday",
                 "saturday", "sunday", "start_date", "end_date"],
    "calendar_dates": ["service_id", "date", "exception_type"],
    "transfers": ["from_stop_id", "to_stop_id", "from_route_id", "to_route_id", "from_trip_id",
                  "to_trip_id", "transfer_type", "min_transfer_time"],
    "shapes": ["shape_id", "shape_pt_lat", "shape_pt_lon", "shape_pt_sequence",
               "shape_dist_traveled"],
    "fare_attributes": ["fare_id", "price", "currency_type", "payment_method", "transfers",
                        "agency_id", "transfer_duration"],
    "fare_rules": ["fare_id", "route_id", "origin_id", "destination_id", "contains_id"],
    "translations": ["table_name", "field_name", "language", "translation", "record_id",
                     "record_sub_id", "field_value"],
    "feed_info": ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date",
                  "feed_end_date", "feed_version", "feed_contact_email", "feed_contact_url"],
    "pathways": ["pathway_id", "from_stop_id", "to_stop_id", "pathway_mode", "is_bidirectional",
                 "length", "traversal_time", "stair_count", "max_slope", "min_width",
                 "signposted_as", "reversed_signposted_as"],
    "levels": ["level_id", "level_index", "level_name"],
    "location_groups": ["location_group_id", "location_group_name"],
    "location_group_stops": ["location_group_id", "stop_id"],
    "booking_rules": ["booking_rule_id", "booking_type", "prior_notice_duration_min",
                      "prior_notice_duration_max", "prior_notice_last_day", "prior_notice_last_time",
                      "prior_notice_start_day", "prior_notice_start_time", "prior_notice_service_id",
                      "message", "pickup_message", "drop_off_message", "phone_number", "info_url",
                      "booking_url"],
}
DEMAND_COLUMNS = ["route_id", "pickup_stop_id", "drop_off_stop_id", "pickup_date", "pickup_time",
                  "drop_off_time"]
DEMAND = "demand"
DEMAND_NAME = "需要情報"
KEYS = ["organization_id", "feed_id"]
FEED_KEYS = [
    "organization_id", "organization_name", "feed_id", "feed_name", "format", "license", "license_url",
    "page_url", "resource_id", "resource_name", "issued_on", "resource_url",
    "credit_name", "source_available_through", "catalog_schema",
]
SOURCE_KEYS = ["url", "sha256", "bytes", "media_type", "retrieved_at", "etag", "last_modified"]


def _get(path: str) -> str:
    return fetch(CATALOG + path, user_agent=USER_AGENT).decode("utf-8")


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _datasets(license_id: str, res_format: str = "GTFS/GTFS-JP") -> list[str]:
    names = []
    for page in range(1, 100):
        body = _get(f"/dataset/?res_format={quote(res_format, safe='')}&license_id={license_id}&page={page}")
        found = re.findall(r'class="dataset-heading">\s*<a href="/dataset/([^"]+)"', body)
        if not found:
            return names
        names += found
    raise RuntimeError("too many pages")


def _resource(dataset: str, resource_id: str, *, expected_format: str | None = None) -> dict | None:
    path = f"/dataset/{dataset}/resource/{resource_id}"
    body = _get(path)
    url = re.search(r'class="resource-url-analytics" href="([^"]+)"', body)
    if not url or not url.group(1).startswith("https://api-public.odpt.org/") or not url.group(1).split("?")[0].endswith(".zip"):
        return None
    description = re.search(r'<meta property="og:description" content="([^"]*)"', body)
    if expected_format is None and description and LIMITED in html.unescape(description.group(1)):
        return None
    if expected_format is not None or dataset in FLEX_RESOURCES:
        fields = {
            _text(label): value
            for label, value in re.findall(r'<th scope="row">(.*?)</th>\s*<td>(.*?)</td>', body, re.S)
        }
        resource_format = _text(fields.get("データ形式", ""))
        if expected_format is None and resource_format != "GTFS/GTFS-JP":
            return None
        if expected_format is not None and resource_format != expected_format:
            raise ValueError(f"{path}: expected {expected_format}")
        license_match = re.search(r'<a href="([^"]+)" rel="dc:rights">', fields.get("ライセンス", ""))
        if expected_format is not None and (
            not license_match or license_match.group(1) != LICENSES["CC-BY-4.0"][1]
        ):
            raise ValueError(f"{path}: expected CC BY 4.0 on the resource")
    name = re.search(r'<h1 class="page-heading">(.*?)</h1>', body, re.S)
    href = html.unescape(url.group(1))
    issued = parse_qs(urlparse(href).query).get("date", [None])[0]
    if issued and not re.fullmatch(r"\d{8}", issued):
        issued = None
    return {
        "resource_id": resource_id,
        "resource_name": _text(name.group(1)) if name else None,
        "resource_url": CATALOG + path,
        # ファイル名に日本語のままのものがある
        "url": quote(href, safe=":/?=&%"),
        "issued_on": f"{issued[:4]}-{issued[4:6]}-{issued[6:8]}" if issued else None,
    }


def _current(resources: list[dict], today: str) -> list[dict]:
    """いま有効なリソース。日付付きの版が並ぶデータセットは、今日までに始まった最新の版（無ければ最も早い版）。"""
    dated = sorted((r for r in resources if r["issued_on"]), key=lambda r: r["issued_on"])
    undated = [r for r in resources if not r["issued_on"]]
    if not dated:
        return undated
    started = [r for r in dated if r["issued_on"] <= today]
    return undated + [started[-1] if started else dated[0]]


def _dataset_metadata(dataset: str) -> tuple[dict, list[str]]:
    body = _get(f"/dataset/{dataset}")
    organization = re.search(r'<li><a href="/organization/([^"/]+)">(.*?)</a></li>', body)
    if not organization:
        raise ValueError("organization not found")
    # 見出しは 1 つ目がデータセット、2 つ目が組織。パンくずの組織名は途中で切られているので、見出しが無いときだけ使う
    headings = re.findall(r'<h1 class="heading">(.*?)</h1>', body, re.S)
    title = headings[0] if headings else dataset
    organization_name = headings[1] if len(headings) > 1 else organization.group(2)
    ids = list(dict.fromkeys(re.findall(r'<li class="resource-item" data-id="([0-9a-f-]+)"', body)))
    credit_name = re.search(r"<li>コンテンツ等の提供者名:\s*(.*?)</li>", body, re.S)
    return {
        "organization_id": organization.group(1),
        "organization_name": _text(organization_name),
        "feed_name": _text(title),
        "credit_name": _text(credit_name.group(1)) if credit_name else _text(organization_name),
        "page_url": f"{CATALOG}/dataset/{dataset}",
    }, ids


def _feeds_of(dataset: str, license_id: str, today: str, kind: str = "GTFS-JP") -> list[dict]:
    metadata, ids = _dataset_metadata(dataset)
    extension_id = TOEI_PATHWAYS_RESOURCE if dataset == "train-toei" else FLEX_RESOURCES.get(dataset)
    resources = [r for r in (_resource(dataset, i) for i in ids if i != extension_id) if r]
    current = _current(resources, today)
    # リソースが 2 つ以上あれば、ファイル名で分ける。ファイル名が重なるときはリソースの ID で分ける
    stems = [Path(unquote(urlparse(r["url"]).path)).stem for r in current]
    if len(set(stems)) < len(stems):
        stems = [r["resource_id"] for r in current]
    name, url = LICENSES[license_id]
    return [
        {
            **metadata,
            "feed_id": dataset if len(current) == 1 else f"{dataset}/{stem}",
            "format": kind,
            "license": name,
            "license_url": url,
            "source_available_through": None,
            "catalog_schema": "gtfs",
            **r,
        }
        for r, stem in zip(current, stems)
    ]


def _try_feeds_of(dataset: str, license_id: str, today: str, kind: str = "GTFS-JP") -> list[dict] | None:
    try:
        return _feeds_of(dataset, license_id, today, kind)
    except Exception as error:  # 1 データセットの失敗で全体を止めない。数はあとで確かめる
        logger.warning("%s: %s", dataset, error)
        return None


def _extension_feed(dataset: str, resource_id: str, expected_format: str) -> dict:
    metadata, ids = _dataset_metadata(dataset)
    if resource_id not in ids:
        raise ValueError(f"{dataset}: resource {resource_id} is no longer listed")
    resource = _resource(dataset, resource_id, expected_format=expected_format)
    if resource is None or not resource["resource_name"]:
        raise ValueError(f"{dataset}: resource {resource_id} has no public ZIP or title")
    license_name, license_url = LICENSES["CC-BY-4.0"]
    is_pathways = resource_id == TOEI_PATHWAYS_RESOURCE
    return {
        **metadata,
        **resource,
        "feed_id": f"{dataset}/{'pathways' if is_pathways else 'flex'}",
        "format": "GTFS-JP" if is_pathways else "GTFS-Flex",
        "license": license_name,
        "license_url": license_url,
        "source_available_through": CONTEST_AVAILABLE_THROUGH,
        "catalog_schema": "pathways" if is_pathways else "gtfs",
        "expected_format": expected_format,
    }


def _extension_feeds(today: str, pool: ThreadPoolExecutor) -> list[dict]:
    if today > CONTEST_AVAILABLE_THROUGH:
        logger.info("odpt: contest distribution ended on %s; excluding Pathways and Flex resources",
                    CONTEST_AVAILABLE_THROUGH)
        return []
    sources = [("train-toei", TOEI_PATHWAYS_RESOURCE, "GTFS/GTFS-JP")]
    sources.extend((dataset, resource, "GTFS-Flex") for dataset, resource in FLEX_RESOURCES.items())
    return list(pool.map(lambda source: _extension_feed(*source), sources))


def _demand_feed(dataset: str, resource_id: str) -> dict:
    """大会期間限定の Flex と同じデータセットに並ぶ需要情報の ZIP。形式 ZIP・CC BY 4.0・名前を確かめる。"""
    metadata, ids = _dataset_metadata(dataset)
    demand = [i for i in ids if i != resource_id]
    resources = [_resource(dataset, i, expected_format="ZIP") for i in demand]
    resources = [r for r in resources if r and DEMAND_NAME in (r["resource_name"] or "")]
    if len(resources) != 1:
        raise ValueError(f"{dataset}: expected one demand information ZIP, found {len(resources)}")
    license_name, license_url = LICENSES["CC-BY-4.0"]
    return {
        **metadata,
        **resources[0],
        "feed_id": f"{dataset}/flex",
        "format": DEMAND,
        "license": license_name,
        "license_url": license_url,
        "source_available_through": CONTEST_AVAILABLE_THROUGH,
        "catalog_schema": "gtfs",
        "expected_format": "ZIP",
    }


def _demand_feeds(today: str, pool: ThreadPoolExecutor) -> list[dict]:
    """需要情報のファイル。Flex の時刻表と同じ配布期限で外す。需要情報を公開していないデータセットは飛ばす。"""
    if today > CONTEST_AVAILABLE_THROUGH:
        return []
    return list(pool.map(lambda source: _demand_feed(*source), [
        (dataset, resource) for dataset, resource in FLEX_RESOURCES.items() if dataset not in NO_DEMAND
    ]))


def _today() -> str:
    return datetime.now(ZoneInfo("Asia/Tokyo")).date().isoformat()


def feeds(today: str) -> list[dict]:
    """取り込むフィードの一覧。"""
    listed = [(name, license_id, "GTFS-JP") for license_id in LICENSES for name in _datasets(license_id)]
    # 大会期間の限定がない GTFS-Flex は、通常のフィードと同じように取る（限定のものは下の extensions）
    listed += [
        (name, license_id, "GTFS-Flex")
        for license_id in LICENSES
        for name in _datasets(license_id, "GTFS-Flex")
        if name not in FLEX_RESOURCES
    ]
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda d: _try_feeds_of(d[0], d[1], today, d[2]), listed))
        extensions = _extension_feeds(today, pool) + _demand_feeds(today, pool)
    failed = results.count(None)
    found = [f for fs in results if fs for f in fs]
    logger.info("odpt: %d datasets, %d feeds, %d datasets failed", len(listed), len(found), failed)
    if failed > len(listed) // 20:
        raise RuntimeError(f"{failed} of {len(listed)} datasets failed")
    return found + extensions


def _download(feed: dict, folder: Path) -> dict | None:
    path = folder / f"{feed['format']}__{feed['feed_id'].replace('/', '__')}.zip"
    try:
        source = fetch_file(feed["url"], path, user_agent=USER_AGENT)
        zipfile.ZipFile(path).close()
    except Exception as error:  # 1 フィードの失敗で全体を止めない。数はあとで確かめる
        if "expected_format" in feed:
            raise RuntimeError(f"{feed['feed_id']}: cannot fetch the declared resource") from error
        logger.warning("%s: %s", feed["feed_id"], error)
        return None
    return {**feed, **source, "path": path}


def _decode(data: bytes) -> str:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp932")


def _members(archive: zipfile.ZipFile) -> dict[str, str]:
    """GTFS のファイル名（拡張子なし）から zip の中の名前へ。フォルダの中に置かれていても拾う。同じ名前が複数あれば浅い方を使う。"""
    names = sorted(archive.namelist(), key=lambda name: name.count("/"), reverse=True)
    return {
        Path(name).stem: name
        for name in names
        if name.endswith(".txt") and Path(name).stem in COLUMNS and not name.startswith("__MACOSX/")
    }


def _rows(archive: zipfile.ZipFile, member: str, columns: list[str]) -> dict[str, list]:
    reader = csv.reader(io.StringIO(_decode(archive.read(member))))
    header = [name.strip() for name in next(reader, [])]
    index = {name: header.index(name) for name in columns if name in header}
    values = {name: [] for name in columns}
    for record in reader:
        if not any(cell.strip() for cell in record):
            continue
        for name in columns:
            i = index.get(name)
            cell = record[i].strip() if i is not None and i < len(record) else ""
            values[name].append(cell or None)
    return values


def _service_end(archive: zipfile.ZipFile) -> str | None:
    """運行日の最後の日（YYYYMMDD）。calendar と calendar_dates のどちらにも無ければ None。"""
    members = _members(archive)
    ends = []
    if "calendar" in members:
        ends += _rows(archive, members["calendar"], ["end_date"])["end_date"]
    if "calendar_dates" in members:
        ends += _rows(archive, members["calendar_dates"], ["date"])["date"]
    ends = [e for e in ends if e and re.fullmatch(r"\d{8}", e)]
    return max(ends) if ends else None


def _in_service(feed: dict, today: str) -> bool:
    try:
        with zipfile.ZipFile(feed["path"]) as archive:
            end = _service_end(archive)
    except Exception:  # 読めないフィードは、次の読み込みで理由を出して除く
        return True
    if end is not None and end < today.replace("-", ""):
        # 版を更新せずに残っている、運行の終わった時刻表（廃止された路線など）
        logger.info("%s: ended on %s", feed["feed_id"], end)
        return False
    return True


def build(data: Path) -> None:
    folder = data / "feeds"
    folder.mkdir(parents=True, exist_ok=True)
    today = _today()
    listed = feeds(today)
    with ThreadPoolExecutor(WORKERS) as pool:
        fetched = [row for row in pool.map(lambda f: _download(f, folder), listed) if row]
    failed = len(listed) - len(fetched)
    logger.info("odpt: fetched %d feeds, %d failed", len(fetched), failed)
    ordinary_count = sum("expected_format" not in feed for feed in listed)
    if failed > ordinary_count // 20:
        raise RuntimeError(f"{failed} of {len(listed)} feeds failed")

    demand = [feed for feed in fetched if feed["format"] == DEMAND]
    fetched = [feed for feed in fetched if feed["format"] != DEMAND and _in_service(feed, today)]
    logger.info("odpt: %d feeds in service, %d demand files", len(fetched), len(demand))

    out = data / "gtfs"
    out.mkdir(parents=True, exist_ok=True)
    schemas = {
        name: pa.schema([(c, pa.string()) for c in KEYS + columns])
        for name, columns in COLUMNS.items()
    }
    writers = {name: pq.ParquetWriter(out / f"{name}.parquet", schema) for name, schema in schemas.items()}
    read = []
    try:
        for feed in fetched:
            # フィードのファイルを全部読めてから書く。途中で読めなくなったフィードは丸ごと除く
            try:
                with zipfile.ZipFile(feed["path"]) as archive:
                    members = _members(archive)
                    tables = {name: _rows(archive, member, COLUMNS[name]) for name, member in members.items()}
                    required = REQUIRED_EXTENSION_MEMBERS.get(feed.get("expected_format"), ())
                    missing = [name for name in sorted(required) if not tables.get(name, {}).get(COLUMNS[name][0])]
                    if missing:
                        raise ValueError(f"missing or empty GTFS files: {', '.join(missing)}")
            except Exception as error:
                if "expected_format" in feed:
                    raise RuntimeError(f"{feed['feed_id']}: cannot read the declared ZIP") from error
                logger.warning("%s/%s: %s", feed["organization_id"], feed["feed_id"], error)
                continue
            for name, values in tables.items():
                count = len(values[COLUMNS[name][0]])
                keys = {k: [feed[k]] * count for k in KEYS}
                writers[name].write_table(pa.table({**keys, **values}, schema=schemas[name]))
            read.append(feed)
    finally:
        for writer in writers.values():
            writer.close()
    unread = len(fetched) - len(read)
    if failed + unread > ordinary_count // 20:
        raise RuntimeError(f"{failed + unread} of {len(listed)} feeds failed")
    fetched = read

    feed_schema = pa.schema([(k, pa.int64() if k == "bytes" else pa.string()) for k in FEED_KEYS + SOURCE_KEYS])
    rows = [{k: feed[k] for k in FEED_KEYS + SOURCE_KEYS} for feed in fetched]
    pq.write_table(pa.Table.from_pylist(rows, schema=feed_schema), data / "feeds.parquet")
    _write_demand(demand, data / "demand", feed_schema)


def _write_demand(demand: list[dict], out: Path, feed_schema: pa.Schema) -> None:
    """需要情報（1 回の乗車ごとの行）。ZIP の中の txt は 1 つ。読めないファイルがあればビルドを止める。"""
    out.mkdir(parents=True, exist_ok=True)
    schema = pa.schema([(c, pa.string()) for c in KEYS + DEMAND_COLUMNS])
    with pq.ParquetWriter(out / "rides.parquet", schema) as writer:
        for feed in demand:
            try:
                with zipfile.ZipFile(feed["path"]) as archive:
                    member = next(n for n in archive.namelist() if n.endswith(".txt") and not n.startswith("__MACOSX/"))
                    values = _rows(archive, member, DEMAND_COLUMNS)
            except Exception as error:
                raise RuntimeError(f"{feed['feed_id']}: cannot read the demand information ZIP") from error
            count = len(values[DEMAND_COLUMNS[0]])
            keys = {k: [feed[k]] * count for k in KEYS}
            writer.write_table(pa.table({**keys, **values}, schema=schema))
    rows = [{k: feed[k] for k in FEED_KEYS + SOURCE_KEYS} for feed in demand]
    pq.write_table(pa.Table.from_pylist(rows, schema=feed_schema), out / "files.parquet")
