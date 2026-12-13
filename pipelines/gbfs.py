"""公共交通オープンデータセンター（ODPT）のデータカタログにある GBFS（シェアサイクル）を取得し、Parquet にする。

- 一覧: ckan.odpt.org のデータセットの検索（形式 GBFS）。ライセンスの欄に CC BY 4.0 があるものだけを取る
  （ハローサイクリングは CC BY 4.0・ODC BY 1.0・ODbL 1.0 から選べるので、CC BY 4.0 で使う）。
  CKAN の API は公開されていないので、ページの HTML を読む
- システムごとの gbfs.json（api-public.odpt.org、登録なしで取れる）から、各フィードの URL をたどる
- ポート（station_information）と空き台数（station_status）は、取得した時点の状態。毎回まるごと取り直す。
  空き台数の履歴は dbt の incremental が積む（models/gbfs/mart/mart_gbfs_station_status.sql）

書き出すもの（data/gbfs/ の下、値はすべて文字列。型は dbt で付ける）:
- systems.parquet: システム（事業者の 1 つのサービス）の一覧とライセンス
- stations.parquet: ポート（1 行が 1 ポート）
- vehicle_types.parquet: 車両の種類
- station_status.parquet: 取得した時点のポートごとの空き台数
"""

import html
import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq
from shared.fetch import fetch

from pipelines.odpt import CATALOG, USER_AGENT, WORKERS, _datasets, _get, _resource, _text

logger = logging.getLogger("pipelines")

# 再配布してよいライセンス。ページのライセンスの欄にある URL の一部
LICENSE_LINK = "creativecommons.org/licenses/by/4.0"
FEEDS = ["system_information", "station_information", "station_status", "vehicle_types"]

SYSTEM_KEYS = [
    "system_id", "organization_id", "organization_name", "dataset_name", "license", "credit",
    "page_url", "gbfs_url", "gbfs_version", "name", "short_name", "operator", "url", "language",
    "timezone", "license_url", "terms_url", "retrieved_at",
]
STATION_KEYS = [
    "system_id", "station_id", "name", "short_name", "lat", "lon", "address", "region_id", "capacity",
    "vehicle_capacity", "is_charging_station", "parking_type", "contact_phone", "rental_uri_web",
    "rental_uri_ios", "rental_uri_android",
]
VEHICLE_TYPE_KEYS = [
    "system_id", "vehicle_type_id", "name", "form_factor", "propulsion_type", "wheel_count",
    "max_range_meters", "max_permitted_speed",
]
STATUS_KEYS = [
    "system_id", "station_id", "snapshot_at", "last_reported", "is_installed", "is_renting",
    "is_returning", "num_bikes_available", "num_bikes_disabled", "num_docks_available",
    "num_docks_disabled", "vehicle_types_available", "vehicle_docks_available",
]


def _json(url: str) -> dict:
    return json.loads(fetch(url, user_agent=USER_AGENT))


def _text_or_none(value) -> str | None:
    """JSON の値を文字列にする。入れ子は JSON のまま、真偽は true・false、空は None。"""
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return str(value)


def _system(dataset: str) -> dict | None:
    body = _get(f"/dataset/{dataset}")
    organization = re.search(r'<li><a href="/organization/([^"/]+)">(.*?)</a></li>', body)
    headings = re.findall(r'<h1 class="heading">(.*?)</h1>', body, re.S)
    notes = re.search(r'<div class="notes embedded-content">(.*?)</div>', body, re.S)
    if not organization or not notes:
        raise ValueError("organization or notes not found")
    hrefs = re.findall(r'href="([^"]+)"', notes.group(1))
    if not any(LICENSE_LINK in h for h in hrefs):
        logger.info("%s: not licensed under CC BY 4.0", dataset)
        return None
    credit = re.search(r"コンテンツ等の提供者名:\s*([^<]+)", notes.group(1))
    ids = re.findall(r'<li class="resource-item" data-id="([0-9a-f-]+)"', body)
    gbfs = [r for r in (_resource_url(dataset, i) for i in dict.fromkeys(ids)) if r and r.endswith("/gbfs.json")]
    if len(gbfs) != 1:
        raise ValueError(f"{len(gbfs)} gbfs.json resources")
    return {
        "organization_id": organization.group(1),
        "organization_name": _text(headings[1] if len(headings) > 1 else organization.group(2)),
        "dataset_name": dataset,
        "license": "CC BY 4.0",
        "credit": _text(html.unescape(credit.group(1))) if credit else None,
        "page_url": f"{CATALOG}/dataset/{dataset}",
        "gbfs_url": gbfs[0],
    }


def _resource_url(dataset: str, resource_id: str) -> str | None:
    body = _get(f"/dataset/{dataset}/resource/{resource_id}")
    url = re.search(r'class="resource-url-analytics" href="([^"]+)"', body)
    return html.unescape(url.group(1)) if url and url.group(1).startswith("https://api-public.odpt.org/") else None


def systems() -> list[dict]:
    datasets = list(dict.fromkeys(_datasets("", "GBFS") ))
    with ThreadPoolExecutor(WORKERS) as pool:
        found = list(pool.map(_try_system, datasets))
    failed = found.count(False)
    if failed:
        raise RuntimeError(f"{failed} of {len(datasets)} GBFS datasets failed")
    return [s for s in found if s]


def _try_system(dataset: str) -> dict | None | bool:
    try:
        return _system(dataset)
    except Exception as error:  # 1 システムの失敗は、数えて全体を止める（空き台数の履歴に穴を空けない）
        logger.warning("%s: %s", dataset, error)
        return False


def _feeds_of(system: dict) -> dict[str, dict]:
    """gbfs.json に載るフィード名から、取得した JSON へ。"""
    index = _json(system["gbfs_url"])
    languages = index["data"]
    listed = (languages.get("ja") or next(iter(languages.values())))["feeds"]
    urls = {f["name"]: f["url"] for f in listed}
    return {name: _json(urls[name]) for name in FEEDS if name in urls} | {"gbfs": index}


def _rows(system: dict, retrieved_at: str) -> dict[str, list[dict]]:
    feeds = _feeds_of(system)
    system_id = system["gbfs_url"].rsplit("/", 2)[-2]
    info = feeds["system_information"]["data"]
    row = {
        **system,
        "system_id": system_id,
        "gbfs_version": feeds["gbfs"].get("version"),
        **{k: info.get(k) for k in ["name", "short_name", "operator", "url", "language", "timezone", "terms_url"]},
        "license_url": info.get("license_url"),
        "retrieved_at": retrieved_at,
    }
    stations = [
        {
            "system_id": system_id,
            **s,
            "rental_uri_web": (s.get("rental_uris") or {}).get("web"),
            "rental_uri_ios": (s.get("rental_uris") or {}).get("ios"),
            "rental_uri_android": (s.get("rental_uris") or {}).get("android"),
        }
        for s in feeds["station_information"]["data"]["stations"]
    ]
    types = [
        {"system_id": system_id, **t}
        for t in (feeds.get("vehicle_types") or {"data": {"vehicle_types": []}})["data"]["vehicle_types"]
    ]
    snapshot_at = datetime.fromtimestamp(feeds["station_status"]["last_updated"], timezone.utc).isoformat()
    status = [
        {"system_id": system_id, "snapshot_at": snapshot_at, **s}
        for s in feeds["station_status"]["data"]["stations"]
    ]
    return {"systems": [row], "stations": stations, "vehicle_types": types, "station_status": status}


def _as_table(rows: list[dict], keys: list[str]) -> pa.Table:
    schema = pa.schema([(k, pa.string()) for k in keys])
    columns = {k: [_text_or_none(r.get(k)) for r in rows] for k in keys}
    # last_reported は UNIX 秒で来る。時刻として読めるよう、そのまま文字列で渡し、dbt で変える
    return pa.table(columns, schema=schema)


def build(data: Path) -> None:
    out = data / "gbfs"
    out.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc).isoformat()
    listed = systems()
    with ThreadPoolExecutor(WORKERS) as pool:
        fetched = list(pool.map(lambda s: _rows(s, retrieved_at), listed))
    keys = {
        "systems": SYSTEM_KEYS, "stations": STATION_KEYS,
        "vehicle_types": VEHICLE_TYPE_KEYS, "station_status": STATUS_KEYS,
    }
    for name, columns in keys.items():
        rows = [r for f in fetched for r in f[name]]
        pq.write_table(_as_table(rows, columns), out / f"{name}.parquet")
        logger.info("gbfs: %s %d rows", name, len(rows))
