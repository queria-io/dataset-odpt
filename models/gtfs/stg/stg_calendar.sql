select
    organization_id, feed_id, service_id,
    {% for day in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday'] -%}
    {{ day }} = '1' as {{ day }},
    {% endfor -%}
    {{ gtfs_date('start_date') }} as start_date,
    {{ gtfs_date('end_date') }} as end_date
from {{ ref('raw_calendar') }}
