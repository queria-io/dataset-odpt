# 公共交通オープンデータセンター（時刻表・デマンド交通・シェアサイクル）

[公共交通オープンデータセンター](https://www.odpt.org/)（ODPT）が配るデータのうち、CC BY 4.0 と CC0 1.0 で提供されるものを、SQL で使えるテーブルにしたデータセットです。

- `gtfs`: 時刻表。GTFS-JP の約 60 フィード（都営地下鉄・東京さくらトラム・日暮里・舎人ライナー・都バスと、地方の路線バス・コミュニティバス・路面電車・船）と、GTFS-Flex の 16 フィード（デマンド交通。乗り降りできる場所と時間帯・予約の決まり）を、GTFS のファイルごとに 1 つのテーブルにまとめています
- `demand`: デマンド交通の利用実績（需要情報）。1 行が 1 回の乗車です
- `gbfs`: シェアサイクル（ドコモ・バイクシェア、ハローサイクリング）のポートと、ポートごとの空き台数の履歴です

## 出典と利用条件

- 出典: 公共交通オープンデータセンターで提供される各事業者・自治体の GTFS-JP・GTFS-Flex・需要情報・GBFS（[データカタログサイト](https://ckan.odpt.org/)）
- 利用条件はフィードごとに `gtfs.feeds` の `license`（CC BY 4.0 か CC0 1.0）です。需要情報は `demand.files`、シェアサイクルは `gbfs.systems` の `license`（どれも CC BY 4.0）にあります。CC BY 4.0 のデータを使うときは、ODPT の案内に従い「【提供者名】、【データの名称】、クリエイティブ・コモンズ・ライセンス 表示 4.0 国際」の形でクレジットを書いてください（提供者名は `organization_name`、名称は `feed_name`。シェアサイクルは `gbfs.systems` の `credit`）
- ハローサイクリングのデータは CC BY 4.0・ODC BY 1.0・ODbL 1.0 から選べます。ここでは CC BY 4.0 で使っています
- Queria が加工したもので、事業者が内容を保証するものではありません。時刻表の内容は各事業者に問い合わせず、このリポジトリの Issue でお知らせください
- 公共交通オープンデータ基本ライセンスとチャレンジ限定ライセンスのデータ（東京メトロ・JR 東日本などの多く）は再配布できないので、収録していません
- 値は変えず、フィードに書かれたままを収録しています

## テーブル

どのテーブルも、`organization_id` と `feed_id` の組でフィードを表します。ID（`stop_id`・`trip_id` など）はフィードの中でだけ一意なので、結合するときは `organization_id` と `feed_id` も条件に入れてください。

| テーブル | 内容（GTFS のファイル） |
| --- | --- |
| `gtfs.feeds` | フィードの一覧。利用条件・版・取得したファイル（feed_info.txt を含む） |
| `gtfs.agency` | 事業者（agency.txt） |
| `gtfs.stops` | 停留所・駅と標柱・のりば（stops.txt） |
| `gtfs.routes` | 路線（routes.txt） |
| `gtfs.trips` | 便（trips.txt） |
| `gtfs.stop_times` | 便ごとの通過時刻（stop_times.txt） |
| `gtfs.calendar` | 運行する曜日と期間（calendar.txt） |
| `gtfs.calendar_dates` | 運行日の例外（calendar_dates.txt） |
| `gtfs.transfers` | 乗り継ぎ（transfers.txt） |
| `gtfs.shapes` | 経路の形（shapes.txt） |
| `gtfs.fare_attributes` | 運賃（fare_attributes.txt） |
| `gtfs.fare_rules` | 運賃の区間（fare_rules.txt） |
| `gtfs.translations` | 名前の読み仮名と他言語（translations.txt） |
| `gtfs.booking_rules` | 予約の決まり。GTFS-Flex だけ（booking_rules.txt） |
| `gtfs.location_groups` | 乗り降りできる場所のまとまり。GTFS-Flex だけ（location_groups.txt） |
| `gtfs.location_group_stops` | まとまりに入る標柱。GTFS-Flex だけ（location_group_stops.txt） |
| `demand.rides` | デマンド交通の 1 回の乗車（乗った標柱・降りた標柱・時刻） |
| `demand.files` | 需要情報のファイルの一覧と利用条件 |
| `gbfs.systems` | シェアサイクルのシステムの一覧と利用条件 |
| `gbfs.stations` | シェアサイクルのポート（取得した時点） |
| `gbfs.vehicle_types` | シェアサイクルの車両の種類（ハローサイクリングだけ） |
| `gbfs.station_status` | ポートごとの空き台数の履歴（3 時間おきに積む） |

## 使い方

都営地下鉄・都電・日暮里・舎人ライナーの路線ごとの駅の数と便の数（全運行区分の合計）:

```sql
SELECT r.route_long_name AS line,
       count(DISTINCT st.stop_id) AS stations,
       count(DISTINCT t.trip_id) AS trips
FROM odpt.gtfs.routes AS r
JOIN odpt.gtfs.trips AS t USING (organization_id, feed_id, route_id)
JOIN odpt.gtfs.stop_times AS st USING (organization_id, feed_id, trip_id)
WHERE r.feed_id = 'train-toei'
GROUP BY ALL
ORDER BY stations DESC;
```

デマンド交通（GTFS-Flex）の便は、`gtfs.feeds` の `format` が `GTFS-Flex` です。乗降できる標柱は `gtfs.stop_times` の `location_group_id` から `gtfs.location_group_stops` を引き、乗降できる時間帯は `start_pickup_drop_off_window`・`end_pickup_drop_off_window` にあります。デマンド交通の路線ごとの標柱の数と、予約の決まり:

```sql
SELECT f.feed_name, r.route_long_name, count(DISTINCT lgs.stop_id) AS stops, any_value(b.prior_notice_duration_min) AS notice_min
FROM odpt.gtfs.feeds AS f
JOIN odpt.gtfs.routes AS r USING (organization_id, feed_id)
JOIN odpt.gtfs.trips AS t USING (organization_id, feed_id, route_id)
JOIN odpt.gtfs.stop_times AS st USING (organization_id, feed_id, trip_id)
JOIN odpt.gtfs.location_group_stops AS lgs USING (organization_id, feed_id, location_group_id)
LEFT JOIN odpt.gtfs.booking_rules AS b ON b.organization_id = st.organization_id AND b.feed_id = st.feed_id AND b.booking_rule_id = st.pickup_booking_rule_id
WHERE f.format = 'GTFS-Flex'
GROUP BY ALL
ORDER BY f.feed_name, r.route_long_name;
```

ポートごとの最新の空き台数（ドコモ・バイクシェアの東京エリア）:

```sql
SELECT s.name, st.num_bikes_available, st.num_docks_available, st.snapshot_at
FROM odpt.gbfs.station_status AS st
JOIN odpt.gbfs.stations AS s USING (system_id, station_id)
WHERE st.system_id = 'docomo-cycle-tokyo'
QUALIFY st.snapshot_at = max(st.snapshot_at) OVER ()
ORDER BY s.name;
```

## 注意

- 版が並ぶデータセットからは、今日までに公開が始まった最新の版だけを取り込んでいます。運行日がすべて過ぎた時刻表（廃止された路線など）は入れていません
- 同じ路線が GTFS データリポジトリ（Queria の `gtfs_data`）にも載っていることがあります。データセットは配布元ごとに分けているので、両方を使うときは重なりに気を付けてください
- `demand.rides` は、デマンド交通のうち利用実績を公開している 15 フィードの乗車です。`pickup_stop_id`・`drop_off_stop_id` は同じ `feed_id` の `gtfs.stops` の `stop_id` です。乗った人数ではなく乗車の回数です
- シェアサイクルの空き台数は、数時間おきの取得です。取得を始める前の履歴はなく、取得できなかった時間は行が抜けます。ドコモ・バイクシェアの東京エリア（`docomo-cycle-tokyo`）のポートは、ほとんど全国（`docomo-cycle`）にも入っているので、重ねて数えないでください
- GTFS-Flex の区域（locations.geojson）は、収録しているフィードにありません。乗り降りできる場所は標柱のまとまり（`gtfs.location_group_stops`）で表されています
- 時刻は運行日の 0 時からの時刻で、日付をまたぐ便は 24 時を超えます。`arrival_seconds`・`departure_seconds` は同じ時刻を秒で表した列です
- GTFS-JP の仕様にない列と、`agency_jp.txt`・`office_jp.txt`・`routes_jp.txt` などの GTFS-JP 独自のファイルは収録していません

## 更新

毎日 5 時 17 分（日本時間）に、データカタログから対象のデータセットを探し直し、テーブルを作り直します。そのほかに 3 時間おきに、シェアサイクルのポートと空き台数だけを取り直し、`gbfs.station_status` に行を足します（時刻表の表はそのままです）。ビルドの手順は [CONTRIBUTING.md](CONTRIBUTING.md) にあります。
