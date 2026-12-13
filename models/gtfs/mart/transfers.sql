{# 乗り継ぎ。1 行が 1 フィードの 1 組の地点（transfers.txt） #}

{{ gtfs_rows('transfers', 'gtfs') }}
order by organization_id, feed_id, from_stop_id, to_stop_id
