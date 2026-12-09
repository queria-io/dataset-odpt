select
    organization_id, feed_id, trip_id,
    try_cast(stop_sequence as integer) as stop_sequence,
    stop_id, arrival_time, departure_time,
    {{ gtfs_seconds('arrival_time') }} as arrival_seconds,
    {{ gtfs_seconds('departure_time') }} as departure_seconds,
    stop_headsign,
    coalesce(try_cast(pickup_type as integer), 0) as pickup_type,
    coalesce(try_cast(drop_off_type as integer), 0) as drop_off_type,
    try_cast(shape_dist_traveled as double) as shape_dist_traveled,
    try_cast(timepoint as integer) as timepoint
from {{ ref('raw_stop_times') }}
