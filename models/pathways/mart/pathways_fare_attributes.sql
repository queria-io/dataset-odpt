{{ config(alias='fare_attributes') }}

{{ gtfs_rows('fare_attributes', 'pathways') }}
order by organization_id, feed_id, fare_id
