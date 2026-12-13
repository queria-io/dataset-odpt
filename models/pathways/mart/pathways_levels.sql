{{ config(alias='levels') }}

{{ gtfs_rows('levels', 'pathways') }}
order by organization_id, feed_id, level_id
