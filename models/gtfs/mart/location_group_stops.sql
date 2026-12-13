{# 場所のまとまりに入る標柱。1 行が 1 グループの 1 標柱（location_group_stops.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_location_group_stops') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, location_group_id, stop_id
