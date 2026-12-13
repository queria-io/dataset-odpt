-- グループと所属する停留所は同じフィードにある
select m.organization_id, m.feed_id, m.location_group_id, m.stop_id
from {{ ref('location_group_stops') }} as m
left join {{ ref('location_groups') }} as g using (organization_id, feed_id, location_group_id)
left join {{ ref('stops') }} as s using (organization_id, feed_id, stop_id)
where g.location_group_id is null or s.stop_id is null
