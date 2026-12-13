{{ config(alias='calendar_dates') }}

{{ gtfs_rows('calendar_dates', 'pathways') }}
order by organization_id, feed_id, service_id, date
