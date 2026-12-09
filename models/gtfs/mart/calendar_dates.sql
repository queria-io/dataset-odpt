{# 運行日の例外。1 行が 1 運行区分の 1 日（calendar_dates.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_calendar_dates') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, service_id, date
