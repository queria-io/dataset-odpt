{{ config(alias='calendar') }}

{{ gtfs_rows('calendar', 'pathways') }}
order by organization_id, feed_id, service_id
