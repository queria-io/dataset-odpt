select
    organization_id, feed_id, service_id,
    {{ gtfs_date('date') }} as date,
    try_cast(exception_type as integer) as exception_type
from {{ ref('raw_calendar_dates') }}
