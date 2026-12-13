{{ config(alias='stop_times') }}

{{ gtfs_rows('stop_times', 'pathways') }}
order by organization_id, feed_id, trip_id, stop_sequence
