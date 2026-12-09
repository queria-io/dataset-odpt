{# 停留所・駅と標柱・のりば。1 行が 1 フィードの 1 地点（stops.txt） #}

select
    t.*,
    case when t.stop_lat between -90 and 90 and t.stop_lon between -180 and 180
        then st_point(t.stop_lon, t.stop_lat) end as geometry,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_stops') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, stop_id
