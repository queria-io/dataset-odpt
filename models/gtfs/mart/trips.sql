{# 便。1 行が 1 フィードの 1 便（trips.txt） #}

{{ gtfs_rows('trips', 'gtfs') }}
order by organization_id, feed_id, trip_id
