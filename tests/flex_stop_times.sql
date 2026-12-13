-- デマンド交通の停車は、乗降場所と時間窓を同じフィードで解決できる
select s.organization_id, s.feed_id, s.trip_id, s.stop_sequence
from {{ ref('stop_times') }} as s
left join {{ ref('location_groups') }} as g using (organization_id, feed_id, location_group_id)
left join {{ ref('booking_rules') }} as p
    on (s.organization_id, s.feed_id, s.pickup_booking_rule_id) = (p.organization_id, p.feed_id, p.booking_rule_id)
left join {{ ref('booking_rules') }} as d
    on (s.organization_id, s.feed_id, s.drop_off_booking_rule_id) = (d.organization_id, d.feed_id, d.booking_rule_id)
left join {{ ref('trips') }} as t
    on (s.organization_id, s.feed_id, s.trip_id) = (t.organization_id, t.feed_id, t.trip_id)
where (
    s.location_group_id is not null
    or s.start_pickup_drop_off_window is not null
    or s.end_pickup_drop_off_window is not null
) and (
    (s.stop_id is null) = (s.location_group_id is null)
    or (s.location_group_id is not null and g.location_group_id is null)
    or s.start_pickup_drop_off_window_seconds is null
    or s.end_pickup_drop_off_window_seconds is null
    or s.start_pickup_drop_off_window_seconds > s.end_pickup_drop_off_window_seconds
    or s.arrival_time is not null
    or s.departure_time is not null
    or (s.pickup_booking_rule_id is not null and p.booking_rule_id is null)
    or (s.drop_off_booking_rule_id is not null and d.booking_rule_id is null)
    or t.trip_id is null
)
