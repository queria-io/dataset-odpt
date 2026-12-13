select
    organization_id, feed_id, stop_id, stop_code, stop_name, tts_stop_name, stop_desc,
    try_cast(stop_lat as double) as stop_lat,
    try_cast(stop_lon as double) as stop_lon,
    zone_id, stop_url,
    coalesce(try_cast(location_type as integer), 0) as location_type,
    parent_station, stop_timezone,
    try_cast(wheelchair_boarding as integer) as wheelchair_boarding,
    platform_code, tts_stop_name, level_id
from {{ ref('raw_stops') }}
