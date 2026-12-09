{# 乗り継ぎ。1 行が 1 フィードの 1 組の地点（transfers.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_transfers') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, from_stop_id, to_stop_id
