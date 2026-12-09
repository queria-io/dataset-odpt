select
    organization_id, feed_id, shape_id,
    try_cast(shape_pt_sequence as integer) as shape_pt_sequence,
    try_cast(shape_pt_lat as double) as shape_pt_lat,
    try_cast(shape_pt_lon as double) as shape_pt_lon,
    try_cast(shape_dist_traveled as double) as shape_dist_traveled
from {{ ref('raw_shapes') }}
