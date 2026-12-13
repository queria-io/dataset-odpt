select system_id, station_id from {{ ref('stations') }} group by all having count(*) > 1
