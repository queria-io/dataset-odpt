{# フィードの一覧。1 行が 1 フィードで、取得したファイルの記録と feed_info.txt を持つ #}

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
    f.retrieved_at
from {{ ref('stg_feeds') }} as f
left join (
    select organization_id, feed_id, any_value(columns(* exclude (organization_id, feed_id)))
    from {{ ref('stg_feed_info') }}
    group by all
) as i using (organization_id, feed_id)
order by f.organization_id, f.feed_id
