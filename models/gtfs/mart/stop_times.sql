{# 便ごとの通過時刻。1 行が 1 便の 1 停車（stop_times.txt） #}

{{ gtfs_rows('stop_times', 'gtfs') }}
order by organization_id, feed_id, trip_id, stop_sequence
