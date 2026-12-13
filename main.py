"""公共交通オープンデータセンター（ODPT）のデータパイプライン。

1. odpt: 自由に使えるライセンスの GTFS-JP・GTFS-Flex と需要情報を取得し、GTFS のファイルごとの Parquet にする
2. gbfs: シェアサイクル（GBFS）のポートと空き台数を取得する
3. dbt: dbt ビルド

SYNC_MODE=snapshot のときは、gbfs だけを取り直して gbfs のモデルだけを作る。時刻表の表はそのまま前の版を持ち越し、
空き台数の履歴だけを短い間隔で積む（.github/workflows/snapshot.yml）。
"""

import logging
import os
from pathlib import Path

from dbt.cli.main import dbtRunner

from pipelines import gbfs, odpt

# dbt の import がルートロガーにハンドラを付けるので、force で付け直す
logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)
logger = logging.getLogger("pipelines")

DATA = Path("data")


def dbt_build(select: list[str]):
    dbt = dbtRunner()
    for command in (["deps"], ["build", *(["--select", *select] if select else [])]):
        result = dbt.invoke(command)
        if not result.success:
            raise SystemExit(f"dbt {' '.join(command)} failed")


def fetch():
    odpt.build(DATA)
    gbfs.build(DATA)


def main():
    snapshot = os.environ.get("SYNC_MODE") == "snapshot"
    if snapshot:
        gbfs.build(DATA)
    else:
        fetch()
    logger.info("dbt build")
    dbt_build(["gbfs"] if snapshot else [])
    if snapshot:
        # 選んだモデルだけを作ると、説明を付ける tabledoc が使う SQL が残らないので、ほかのモデルも compile する
        if not dbtRunner().invoke(["compile", "--quiet"]).success:
            raise SystemExit("dbt compile failed")


if __name__ == "__main__":
    main()
