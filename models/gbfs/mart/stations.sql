{# シェアサイクルのポート。1 行が 1 システムの 1 ポートで、取得した時点の状態（昔のポートは残らない） #}

select
    t.*,
    case when t.lat between -90 and 90 and t.lon between -180 and 180
        then st_point(t.lon, t.lat) end as geometry,
    s.page_url as source_url
from {{ ref('stg_stations') }} as t
join {{ ref('stg_systems') }} as s using (system_id)
order by system_id, station_id
