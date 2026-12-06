"""公共交通オープンデータセンター（ODPT）のデータパイプライン。

1. odpt: 自由に使えるライセンスの GTFS-JP を取得し、GTFS のファイルごとの Parquet にする
2. dbt: dbt ビルド
"""

import logging
from pathlib import Path

from dbt.cli.main import dbtRunner

from pipelines import odpt

# dbt の import がルートロガーにハンドラを付けるので、force で付け直す
logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)
logger = logging.getLogger("pipelines")

DATA = Path("data")


def dbt_build():
    dbt = dbtRunner()
    for command in (["deps"], ["build"]):
        result = dbt.invoke(command)
        if not result.success:
            raise SystemExit(f"dbt {' '.join(command)} failed")


def fetch():
    odpt.build(DATA)


def main():
    fetch()
    logger.info("dbt build")
    dbt_build()


if __name__ == "__main__":
    main()
