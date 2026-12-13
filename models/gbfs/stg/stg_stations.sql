select
    system_id, station_id, name, short_name,
    try_cast(lat as double) as lat,
    try_cast(lon as double) as lon,
    address, region_id,
    -- ドコモ・バイクシェアは capacity、ハローサイクリングは vehicle_capacity（文字列）
    coalesce(try_cast(capacity as integer), try_cast(vehicle_capacity as integer)) as capacity,
    is_charging_station = 'true' as is_charging_station,
    parking_type, contact_phone, rental_uri_web, rental_uri_ios, rental_uri_android
from {{ ref('raw_stations') }}
