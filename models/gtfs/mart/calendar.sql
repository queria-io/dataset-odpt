{# 運行日の曜日と期間。1 行が 1 フィードの 1 運行区分（calendar.txt） #}

{{ gtfs_rows('calendar', 'gtfs') }}
order by organization_id, feed_id, service_id
