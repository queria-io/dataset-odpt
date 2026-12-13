{{ config(alias='agency') }}

{{ gtfs_rows('agency', 'pathways') }}
order by organization_id, feed_id, agency_id
