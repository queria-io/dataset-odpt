# 公共交通オープンデータセンターの時刻表

[公共交通オープンデータセンター](https://www.odpt.org/)（ODPT）が配る GTFS-JP のうち、CC BY 4.0 と CC0 1.0 で提供される時刻表を、SQL で使えるテーブルにしたデータセットです。都営地下鉄・東京さくらトラム・日暮里・舎人ライナー・都バスと、地方の路線バス・コミュニティバス・路面電車・船の約 60 フィードを、GTFS のファイルごとに 1 つのテーブルにまとめています。

## 出典と利用条件

- 出典: 公共交通オープンデータセンターで提供される各事業者・自治体の GTFS-JP（[データカタログサイト](https://ckan.odpt.org/)）
- 利用条件はフィードごとに `feeds` の `license`（CC BY 4.0 か CC0 1.0）です。CC BY 4.0 のフィードを使うときは、ODPT の案内に従い「【提供者名】、【データの名称】、クリエイティブ・コモンズ・ライセンス 表示 4.0 国際」の形でクレジットを書いてください（提供者名は `organization_name`、名称は `feed_name`）
- Queria が加工したもので、事業者が内容を保証するものではありません。時刻表の内容は各事業者に問い合わせず、このリポジトリの Issue でお知らせください
- 公共交通オープンデータ基本ライセンスとチャレンジ限定ライセンスのデータ（東京メトロ・JR 東日本などの多く）は再配布できないので、収録していません
- 値は変えず、フィードに書かれたままを収録しています

## テーブル

どのテーブルも、`organization_id` と `feed_id` の組でフィードを表します。ID（`stop_id`・`trip_id` など）はフィードの中でだけ一意なので、結合するときは `organization_id` と `feed_id` も条件に入れてください。

| テーブル | 内容（GTFS のファイル） |
| --- | --- |
| `main.feeds` | フィードの一覧。利用条件・版・取得したファイル（feed_info.txt を含む） |
| `main.agency` | 事業者（agency.txt） |
| `main.stops` | 停留所・駅と標柱・のりば（stops.txt） |
| `main.routes` | 路線（routes.txt） |
| `main.trips` | 便（trips.txt） |
| `main.stop_times` | 便ごとの通過時刻（stop_times.txt） |
| `main.calendar` | 運行する曜日と期間（calendar.txt） |
| `main.calendar_dates` | 運行日の例外（calendar_dates.txt） |
| `main.transfers` | 乗り継ぎ（transfers.txt） |
| `main.shapes` | 経路の形（shapes.txt） |
| `main.fare_attributes` | 運賃（fare_attributes.txt） |
| `main.fare_rules` | 運賃の区間（fare_rules.txt） |
| `main.translations` | 名前の読み仮名と他言語（translations.txt） |

## 使い方

都営地下鉄・都電・日暮里・舎人ライナーの路線ごとの駅の数と便の数（全運行区分の合計）:

```sql
SELECT r.route_long_name AS line,
       count(DISTINCT st.stop_id) AS stations,
       count(DISTINCT t.trip_id) AS trips
FROM odpt.main.routes AS r
JOIN odpt.main.trips AS t USING (organization_id, feed_id, route_id)
JOIN odpt.main.stop_times AS st USING (organization_id, feed_id, trip_id)
WHERE r.feed_id = 'train-toei'
GROUP BY ALL
ORDER BY stations DESC;
```

## 注意

- 版が並ぶデータセットからは、今日までに公開が始まった最新の版だけを取り込んでいます。運行日がすべて過ぎた時刻表（廃止された路線など）は入れていません
- 同じ路線が GTFS データリポジトリ（Queria の `gtfs_data`）にも載っていることがあります。データセットは配布元ごとに分けているので、両方を使うときは重なりに気を付けてください
- 時刻は運行日の 0 時からの時刻で、日付をまたぐ便は 24 時を超えます。`arrival_seconds`・`departure_seconds` は同じ時刻を秒で表した列です
- GTFS-JP の仕様にない列と、`agency_jp.txt`・`office_jp.txt`・`routes_jp.txt` などの GTFS-JP 独自のファイルは収録していません

## 更新

毎日 5 時 17 分（日本時間）に、データカタログから対象のデータセットを探し直し、テーブルを作り直します。ビルドの手順は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。
