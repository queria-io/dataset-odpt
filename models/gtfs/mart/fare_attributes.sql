{# 運賃。1 行が 1 フィードの 1 運賃（fare_attributes.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_fare_attributes') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, fare_id
