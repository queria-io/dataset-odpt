{# 路線（系統）。1 行が 1 フィードの 1 路線（routes.txt） #}

{{ gtfs_rows('routes', 'gtfs') }}
order by organization_id, feed_id, route_id
