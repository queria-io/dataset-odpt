{{ config(alias='pathways') }}

{{ gtfs_rows('pathways', 'pathways') }}
order by organization_id, feed_id, pathway_id
