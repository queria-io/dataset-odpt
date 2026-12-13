{{ config(alias='translations') }}

{{ gtfs_rows('translations', 'pathways') }}
order by organization_id, feed_id, table_name, field_name, language, record_id, record_sub_id, field_value
