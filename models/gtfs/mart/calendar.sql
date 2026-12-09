{# 運行日の曜日と期間。1 行が 1 フィードの 1 運行区分（calendar.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_calendar') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, service_id
