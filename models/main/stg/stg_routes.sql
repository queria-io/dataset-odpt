select
    organization_id, feed_id, route_id, agency_id, route_short_name, route_long_name, route_desc,
    try_cast(route_type as integer) as route_type,
    route_url, route_color, route_text_color,
    try_cast(route_sort_order as integer) as route_sort_order,
    jp_parent_route_id
from {{ ref('raw_routes') }}
