{# 運賃の適用区間。1 行が 1 運賃の 1 区間（fare_rules.txt） #}

{{ gtfs_rows('fare_rules', 'gtfs') }}
order by organization_id, feed_id, fare_id, route_id, origin_id, destination_id
