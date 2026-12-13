select
    organization_id, feed_id, route_id, pickup_stop_id, drop_off_stop_id,
    {{ gtfs_date('pickup_date') }} as pickup_date,
    pickup_time, drop_off_time,
    {{ gtfs_seconds('pickup_time') }} as pickup_seconds,
    {{ gtfs_seconds('drop_off_time') }} as drop_off_seconds
from {{ ref('raw_rides') }}
