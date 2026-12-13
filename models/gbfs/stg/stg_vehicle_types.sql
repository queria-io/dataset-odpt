select
    system_id, vehicle_type_id, name, form_factor, propulsion_type,
    try_cast(wheel_count as integer) as wheel_count,
    try_cast(max_range_meters as integer) as max_range_meters,
    try_cast(max_permitted_speed as integer) as max_permitted_speed
from {{ ref('raw_vehicle_types') }}
