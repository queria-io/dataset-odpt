{# 運行日の例外。1 行が 1 運行区分の 1 日（calendar_dates.txt） #}

{{ gtfs_rows('calendar_dates', 'gtfs') }}
order by organization_id, feed_id, service_id, date
