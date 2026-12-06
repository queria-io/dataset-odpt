{{ config(severity='warn') }}
-- 停留所・駅は日本の中にある。外れた地点は元データの誤り（緯度と経度の入れ違いなど）なので、値は直さずに知らせるだけにする
select organization_id, feed_id, stop_id, stop_lat, stop_lon
from {{ ref('stops') }}
where stop_lat is not null
  and not (stop_lat between 20 and 46 and stop_lon between 122 and 154.5)
