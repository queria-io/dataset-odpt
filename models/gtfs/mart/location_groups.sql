{# 乗降できる場所のまとまり。1 行が 1 フィードの 1 グループ（location_groups.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_location_groups') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, location_group_id
