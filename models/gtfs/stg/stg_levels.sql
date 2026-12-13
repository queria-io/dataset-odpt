select
    organization_id, feed_id, level_id,
    try_cast(level_index as double) as level_index,
    level_name
from {{ ref('raw_levels') }}
