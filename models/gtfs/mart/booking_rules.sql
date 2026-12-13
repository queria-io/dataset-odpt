{# 予約の決まり。1 行が 1 フィードの 1 つの決まり（booking_rules.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_booking_rules') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, booking_rule_id
