-- 乗車の乗った標柱は、同じフィードの stops にある。ない行は 1% 未満
-- （川越・平川・富岡は、需要情報にだけある標柱がある）
select count(*) filter (where s.stop_id is null) as missing, count(*) as total
from {{ ref('rides') }} as r
left join {{ ref('stops') }} as s
    on s.organization_id = r.organization_id and s.feed_id = r.feed_id and s.stop_id = r.pickup_stop_id
having missing > total / 100
