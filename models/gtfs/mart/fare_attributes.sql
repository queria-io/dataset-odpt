{# 運賃。1 行が 1 フィードの 1 運賃（fare_attributes.txt） #}

{{ gtfs_rows('fare_attributes', 'gtfs') }}
order by organization_id, feed_id, fare_id
