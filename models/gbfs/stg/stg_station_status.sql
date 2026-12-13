select
    system_id, station_id,
    cast(snapshot_at as timestamptz) as snapshot_at,
    to_timestamp(try_cast(last_reported as bigint)) as last_reported,
    is_installed = 'true' as is_installed,
    is_renting = 'true' as is_renting,
    is_returning = 'true' as is_returning,
    try_cast(num_bikes_available as integer) as num_bikes_available,
    try_cast(num_bikes_disabled as integer) as num_bikes_disabled,
    try_cast(num_docks_available as integer) as num_docks_available,
    try_cast(num_docks_disabled as integer) as num_docks_disabled,
    vehicle_types_available, vehicle_docks_available
from {{ ref('raw_station_status') }}
