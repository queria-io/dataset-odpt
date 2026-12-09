{# 路線（系統）。1 行が 1 フィードの 1 路線（routes.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_routes') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, route_id
