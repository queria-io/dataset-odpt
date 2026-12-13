{{ config(alias='fare_rules') }}

{{ gtfs_rows('fare_rules', 'pathways') }}
order by organization_id, feed_id, fare_id, route_id, origin_id, destination_id
