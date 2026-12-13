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
- 型は dbt の stg で付けます。読めない値（数でない数など）は NULL にします

## PR でのビルド確認

PR を出すと Build ワークフローが、公開せずに取得と `dbt build` だけを流します（`ci/profiles.yml` の手元の DuckDB ファイルに作る）。
