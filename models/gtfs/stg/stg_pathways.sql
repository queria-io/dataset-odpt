select
    organization_id, feed_id, pathway_id, from_stop_id, to_stop_id,
    try_cast(pathway_mode as integer) as pathway_mode,
    try_cast(is_bidirectional as integer) as is_bidirectional,
    try_cast(length as double) as length,
    try_cast(traversal_time as integer) as traversal_time,
    try_cast(stair_count as integer) as stair_count,
    try_cast(max_slope as double) as max_slope,
    try_cast(min_width as double) as min_width,
    signposted_as, reversed_signposted_as
from {{ ref('raw_pathways') }}
