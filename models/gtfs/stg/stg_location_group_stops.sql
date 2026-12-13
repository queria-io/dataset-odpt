select
    organization_id, feed_id, location_group_id, stop_id
from {{ ref('raw_location_group_stops') }}
