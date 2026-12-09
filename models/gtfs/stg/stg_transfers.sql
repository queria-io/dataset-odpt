select
    organization_id, feed_id, from_stop_id, to_stop_id, from_route_id, to_route_id,
    from_trip_id, to_trip_id,
    try_cast(transfer_type as integer) as transfer_type,
    try_cast(min_transfer_time as integer) as min_transfer_time
from {{ ref('raw_transfers') }}
