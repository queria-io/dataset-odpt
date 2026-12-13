{{ config(alias='trips') }}

{{ gtfs_rows('trips', 'pathways') }}
order by organization_id, feed_id, trip_id
