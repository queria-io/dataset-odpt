select
    organization_id, feed_id, route_id, service_id, trip_id, trip_headsign, trip_short_name,
    try_cast(direction_id as integer) as direction_id,
    block_id, shape_id,
    try_cast(wheelchair_accessible as integer) as wheelchair_accessible,
    try_cast(bikes_allowed as integer) as bikes_allowed,
    jp_trip_desc, jp_trip_desc_symbol, jp_office_id, jp_pattern_id
from {{ ref('raw_trips') }}
