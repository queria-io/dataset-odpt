{# 運賃の適用区間。1 行が 1 運賃の 1 区間（fare_rules.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_fare_rules') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, fare_id, route_id, origin_id, destination_id
