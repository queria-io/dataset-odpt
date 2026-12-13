select
    organization_id, feed_id, location_group_id, location_group_name
from {{ ref('raw_location_groups') }}
