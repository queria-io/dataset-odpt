{{ config(alias='routes') }}

{{ gtfs_rows('routes', 'pathways') }}
order by organization_id, feed_id, route_id
