"""公共交通オープンデータセンター（ODPT）のデータカタログから、自由に使える GTFS-JP・GTFS-Flex と需要情報を取得し、ファイルごとの Parquet にする。

- 一覧: ckan.odpt.org のデータセットの検索（形式 GTFS/GTFS-JP と GTFS-Flex、ライセンス CC BY 4.0・CC0 1.0）。
  CKAN の API は公開されていないので、検索結果とデータセット・リソースのページの HTML を読む
- 各データセットのうち、いま有効なリソース（登録なしで取れる api-public.odpt.org の zip）を取得する
- GTFS-Flex のデータセットには、実際の利用実績（需要情報）の zip が並ぶ。形式が zip で名前に「需要情報」を含むものを demand に取り込む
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
from datetime import date
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse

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
# 検索の形式（CKAN の res_format）と、feeds の format に書く名前
FORMATS = {"GTFS/GTFS-JP": "GTFS-JP", "GTFS-Flex": "GTFS-Flex"}
DEMAND = "demand"
DEMAND_NAME = "需要情報"
# 期間を限って公開しているリソース。ライセンスが CC BY でも、説明でコンテストの外の利用を断っている
LIMITED = "コンテスト期間限定"

# 取り込む GTFS のファイルと列（GTFS と GTFS-JP の仕様にある列）。ここに無い列は読まない
COLUMNS = {
    "agency": ["agency_id", "agency_name", "agency_url", "agency_timezone", "agency_lang",
               "agency_phone", "agency_fare_url", "agency_email"],
    "stops": ["stop_id", "stop_code", "stop_name", "tts_stop_name", "stop_desc", "stop_lat",
              "stop_lon", "zone_id", "stop_url", "location_type", "parent_station", "stop_timezone",
              "wheelchair_boarding", "platform_code"],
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
    "booking_rules": ["booking_rule_id", "booking_type", "prior_notice_duration_min",
                      "prior_notice_duration_max", "prior_notice_last_day", "prior_notice_last_time",
                      "prior_notice_start_day", "prior_notice_start_time", "prior_notice_service_id",
                      "message", "pickup_message", "drop_off_message", "phone_number", "info_url",
                      "booking_url"],
    "location_groups": ["location_group_id", "location_group_name"],
    "location_group_stops": ["location_group_id", "stop_id"],
    "feed_info": ["feed_publisher_name", "feed_publisher_url", "feed_lang", "feed_start_date",
                  "feed_end_date", "feed_version", "feed_contact_email", "feed_contact_url"],
}
KEYS = ["organization_id", "feed_id"]
DEMAND_COLUMNS = ["route_id", "pickup_stop_id", "drop_off_stop_id", "pickup_date", "pickup_time",
                  "drop_off_time"]
FEED_KEYS = [
    "organization_id", "organization_name", "feed_id", "feed_name", "format", "license", "license_url",
    "page_url", "resource_id", "resource_name", "issued_on",
]
SOURCE_KEYS = ["url", "sha256", "bytes", "media_type", "retrieved_at", "etag", "last_modified"]


def _get(path: str) -> str:
    return fetch(CATALOG + path, user_agent=USER_AGENT).decode("utf-8")


def _text(fragment: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", fragment))).strip()


def _datasets(res_format: str, license_id: str) -> list[str]:
    names = []
    for page in range(1, 100):
        body = _get(f"/dataset/?res_format={quote(res_format, safe='')}&license_id={license_id}&page={page}")
        found = re.findall(r'class="dataset-heading">\s*<a href="/dataset/([^"]+)"', body)
        if not found:
            return names
        names += found
    raise RuntimeError("too many pages")


def _resource(dataset: str, resource_id: str) -> dict | None:
    body = _get(f"/dataset/{dataset}/resource/{resource_id}")
    url = re.search(r'class="resource-url-analytics" href="([^"]+)"', body)
    if not url or not url.group(1).startswith("https://api-public.odpt.org/") or not url.group(1).split("?")[0].endswith(".zip"):
        return None
    description = re.search(r'<meta property="og:description" content="([^"]*)"', body)
    if description and LIMITED in html.unescape(description.group(1)):
        return None
    name = re.search(r'<h1 class="page-heading">(.*?)</h1>', body, re.S)
    href = html.unescape(url.group(1))
    issued = parse_qs(urlparse(href).query).get("date", [None])[0]
    if issued and not re.fullmatch(r"\d{8}", issued):
        issued = None
    return {
        "resource_id": resource_id,
        "resource_name": _text(name.group(1)) if name else None,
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


def _feeds_of(dataset: str, license_id: str, today: str, kind: str) -> list[dict]:
    body = _get(f"/dataset/{dataset}")
    organization = re.search(r'<li><a href="/organization/([^"/]+)">(.*?)</a></li>', body)
    if not organization:
        raise ValueError("organization not found")
    # 見出しは 1 つ目がデータセット、2 つ目が組織。パンくずの組織名は途中で切られているので、見出しが無いときだけ使う
    headings = re.findall(r'<h1 class="heading">(.*?)</h1>', body, re.S)
    title = headings[0] if headings else dataset
    organization_name = headings[1] if len(headings) > 1 else organization.group(2)
    items = dict(re.findall(r'<li class="resource-item" data-id="([0-9a-f-]+)">(.*?)</li>', body, re.S))
    formats = {i: (re.search(r'data-format="([^"]*)"', rest) or [None, ""])[1] for i, rest in items.items()}
    # GTFS-Flex のデータセットは、GTFS-Flex の zip のほかに需要情報の zip を並べている
    wanted = [i for i, f in formats.items() if kind != "GTFS-Flex" or f == "gtfs-flex"]
    resources = [r for r in (_resource(dataset, i) for i in wanted) if r]
    current = _current(resources, today)
    # リソースが 2 つ以上あれば、ファイル名で分ける。ファイル名が重なるときはリソースの ID で分ける
    stems = [Path(unquote(urlparse(r["url"]).path)).stem for r in current]
    if len(set(stems)) < len(stems):
        stems = [r["resource_id"] for r in current]
    name, url = LICENSES[license_id]
    base = {
        "organization_id": organization.group(1),
        "organization_name": _text(organization_name),
        "feed_name": _text(title),
        "license": name,
        "license_url": url,
        "page_url": f"{CATALOG}/dataset/{dataset}",
    }
    rows = [
        {
            **base,
            "feed_id": dataset if len(current) == 1 else f"{dataset}/{stem}",
            "format": kind,
            **r,
        }
        for r, stem in zip(current, stems)
    ]
    if kind == "GTFS-Flex" and len(current) == 1:
        # 需要情報は、同じデータセットの Flex の時刻表と同じ feed_id で結ぶ
        rows += [
            {**base, "feed_id": dataset, "format": DEMAND, **r}
            for r in (_resource(dataset, i) for i, f in formats.items() if f == "zip")
            if r and DEMAND_NAME in (r["resource_name"] or "")
        ]
    return rows


def _try_feeds_of(dataset: str, license_id: str, today: str, kind: str) -> list[dict] | None:
    try:
        return _feeds_of(dataset, license_id, today, kind)
    except Exception as error:  # 1 データセットの失敗で全体を止めない。数はあとで確かめる
        logger.warning("%s: %s", dataset, error)
        return None


def feeds() -> list[dict]:
    """取り込むフィードの一覧（GTFS-JP・GTFS-Flex の時刻表と、需要情報のファイル）。"""
    today = date.today().isoformat()
    listed = [
        (name, license_id, kind)
        for res_format, kind in FORMATS.items()
        for license_id in LICENSES
        for name in _datasets(res_format, license_id)
    ]
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda d: _try_feeds_of(d[0], d[1], today, d[2]), listed))
    failed = results.count(None)
    found = [f for fs in results if fs for f in fs]
    logger.info("odpt: %d datasets, %d files, %d datasets failed", len(listed), len(found), failed)
    if failed > len(listed) // 20:
        raise RuntimeError(f"{failed} of {len(listed)} datasets failed")
    return found


def _download(feed: dict, folder: Path) -> dict | None:
    path = folder / f"{feed['format']}__{feed['feed_id'].replace('/', '__')}.zip"
    try:
        source = fetch_file(feed["url"], path, user_agent=USER_AGENT)
        zipfile.ZipFile(path).close()
    except Exception as error:  # 1 フィードの失敗で全体を止めない。数はあとで確かめる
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
    listed = feeds()
    with ThreadPoolExecutor(WORKERS) as pool:
        fetched = [row for row in pool.map(lambda f: _download(f, folder), listed) if row]
    failed = len(listed) - len(fetched)
    logger.info("odpt: fetched %d feeds, %d failed", len(fetched), failed)
    if failed > len(listed) // 20:
        raise RuntimeError(f"{failed} of {len(listed)} feeds failed")

    today = date.today().isoformat()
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
                    tables = {name: _rows(archive, member, COLUMNS[name]) for name, member in _members(archive).items()}
            except Exception as error:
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
    if failed + unread > len(listed) // 20:
        raise RuntimeError(f"{failed + unread} of {len(listed)} feeds failed")
    fetched = read

    feed_schema = pa.schema([(k, pa.int64() if k == "bytes" else pa.string()) for k in FEED_KEYS + SOURCE_KEYS])
    rows = [{k: feed[k] for k in FEED_KEYS + SOURCE_KEYS} for feed in fetched]
    pq.write_table(pa.Table.from_pylist(rows, schema=feed_schema), data / "feeds.parquet")
    _write_demand(demand, data / "demand", feed_schema)


def _write_demand(demand: list[dict], out: Path, feed_schema: pa.Schema) -> None:
    """需要情報（1 回の乗車ごとの行）。zip の中の txt は 1 つ。読めないファイルは丸ごと除く。"""
    out.mkdir(parents=True, exist_ok=True)
    schema = pa.schema([(c, pa.string()) for c in KEYS + DEMAND_COLUMNS])
    kept = []
    with pq.ParquetWriter(out / "rides.parquet", schema) as writer:
        for feed in demand:
            try:
                with zipfile.ZipFile(feed["path"]) as archive:
                    member = next(n for n in archive.namelist() if n.endswith(".txt") and not n.startswith("__MACOSX/"))
                    values = _rows(archive, member, DEMAND_COLUMNS)
            except Exception as error:
                logger.warning("%s: %s", feed["feed_id"], error)
                continue
            count = len(values[DEMAND_COLUMNS[0]])
            keys = {k: [feed[k]] * count for k in KEYS}
            writer.write_table(pa.table({**keys, **values}, schema=schema))
            kept.append(feed)
    rows = [{k: feed[k] for k in FEED_KEYS + SOURCE_KEYS} for feed in kept]
    pq.write_table(pa.Table.from_pylist(rows, schema=feed_schema), out / "files.parquet")
