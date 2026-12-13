-- ポートは日本の中にある。外れた地点は元データの誤りなので、値は直さずに知らせるだけにする
{{ config(severity='warn') }}
select system_id, station_id, lat, lon
from {{ ref('stations') }}
where not (lat between 20 and 46 and lon between 122 and 154.5)
