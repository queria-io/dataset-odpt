# ビルドと更新

データセットの概要は [README.md](README.md) にあります。ここにはこのリポジトリでデータセットをビルド・更新する手順を書きます。

## ビルド

```bash
git clone https://github.com/queria-io/dataset-shared.git shared  # 更新は git -C shared pull
uv sync
scripts/build.sh   # fdl clone → python main.py → fdl commit
```

毎回、対象のフィードの zip（合わせて約 30MB）をまるごと取り直して、表を作り直します。一覧と取得で約 1 分半、dbt のビルドは 10 秒ほどです。

- `pipelines/odpt.py` がデータカタログ（ckan.odpt.org）を検索し、形式が GTFS/GTFS-JP でライセンスが CC BY 4.0 か CC0 1.0 のデータセットを集めます。CKAN の API は公開されていないので、検索結果とデータセット・リソースのページの HTML を読みます
- 取得するのは、登録なしで取れる api-public.odpt.org の ZIP だけです。限定配布の都営 GTFS-Pathways と GTFS-Flex 15 本は、対象のリソース ID を指定し、個別ページで形式と CC BY 4.0 を確認してから取得します
- 版（URL の date）が並ぶデータセットは、今日までに始まった最新の版を取ります。運行日（calendar・calendar_dates）がすべて過ぎたフィードは除きます
- 各フィードの GTFS のファイルを読み、ファイルごとに 1 つの Parquet（値はすべて文字列）に書きます。読むのは GTFS・GTFS-JP の仕様にある列だけです。文字コードは UTF-8 で読み、読めなければ Shift_JIS（cp932）で読みます
- 通常のフィードは取得・読み込みに失敗したものを飛ばし、失敗が 5% を超えたらビルドを止めます
- 限定配布のリソースは、日本時間の配布終了日まで、ページ・ZIP の取得失敗、形式・ライセンスの不一致、必要ファイルの欠落でビルドを止めます。翌日から取得対象から外し、公開テーブルを作り直します。以前の ZIP を新しい取得として扱うことはありません
- 期間の限定がない GTFS-Flex（形式 GTFS-Flex、CC BY 4.0）のデータセットは、通常のフィードと同じように取ります。大会期間限定の GTFS-Flex 15 本と同じデータセットに並ぶ需要情報の ZIP（形式 ZIP で名前に「需要情報」を含むもの、`demand`）は、時刻表と同じ配布期限で、形式と CC BY 4.0 を確かめて取ります
- `pipelines/gbfs.py` は、形式 GBFS のデータセットのうち、ライセンスの欄に CC BY 4.0 があるものを取ります。システムごとの gbfs.json から station_information・station_status・system_information・vehicle_types をたどります。空き台数（`gbfs.station_status`）は incremental で、前の版の行は残して、今回の取得の行を足します（`system_id` と `snapshot_at` で置き換えるので、同じ取得を流し直しても重なりません）
- 取得に失敗したフィードは飛ばします。全体の 5% を超えて失敗したらビルドを止めます
- 型は dbt の stg で付けます。読めない値（数でない数など）は NULL にします

## 空き台数の履歴

`.github/workflows/snapshot.yml` が 3 時間おきに共通の Apply を `mode: snapshot` で呼びます。`main.py` は `SYNC_MODE=snapshot` のとき、`pipelines/gbfs.py` だけを実行して `dbt build --select gbfs` を流し、時刻表の表は前の版のファイルをそのまま持ち越します。間隔を変えるときは、このワークフローの cron を直します。手元で試すときは `SYNC_MODE=snapshot DBT_PROFILES_DIR=ci uv run python main.py` で、ローカルの DuckDB に積まれます。

## PR でのビルド確認

PR を出すと Build ワークフローが、公開せずに取得と `dbt build` だけを流します（`ci/profiles.yml` の手元の DuckDB ファイルに作る）。
