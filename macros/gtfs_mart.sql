{% macro gtfs_rows(table_name, catalog_schema) %}
select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_' ~ table_name) }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
where f.catalog_schema = '{{ catalog_schema }}'
{% endmacro %}

{% macro gtfs_stops(catalog_schema) %}
select
    {% if catalog_schema == 'pathways' %}
    t.*,
    {% else %}
    t.* exclude (level_id),
    {% endif %}
    case when t.stop_lat between -90 and 90 and t.stop_lon between -180 and 180
        then st_point(t.stop_lon, t.stop_lat) end as geometry,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_stops') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
where f.catalog_schema = '{{ catalog_schema }}'
order by organization_id, feed_id, stop_id
{% endmacro %}

{% macro gtfs_feeds(catalog_schema) %}
select
    f.organization_id,
    f.organization_name,
    f.feed_id,
    f.feed_name,
    f.format,
    f.license,
    f.license_url,
    f.resource_id,
    f.resource_name,
    f.issued_on as issued_date,
    i.feed_publisher_name as publisher_name,
    i.feed_version,
    i.feed_start_date,
    i.feed_end_date,
    f.page_url as source_url,
    f.url as file_url,
    f.sha256,
    f.bytes,
    f.media_type,
    f.retrieved_at,
    f.resource_url,
    f.credit_name,
    f.source_available_through
from {{ ref('stg_feeds') }} as f
left join (
    select organization_id, feed_id, any_value(columns(* exclude (organization_id, feed_id)))
    from {{ ref('stg_feed_info') }}
    group by all
) as i using (organization_id, feed_id)
where f.catalog_schema = '{{ catalog_schema }}'
order by f.organization_id, f.feed_id
{% endmacro %}
