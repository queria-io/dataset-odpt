{# 需要情報。1 行がデマンド交通の 1 回の乗車 #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_rides') }} as t
join {{ ref('stg_files') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, pickup_date, pickup_time, route_id, pickup_stop_id, drop_off_stop_id
