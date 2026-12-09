{# 運行経路の形。1 行が 1 経路の 1 点（shapes.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_shapes') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, shape_id, shape_pt_sequence
