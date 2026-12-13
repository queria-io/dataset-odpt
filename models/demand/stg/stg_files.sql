select
    organization_id, organization_name, feed_id, feed_name, license, license_url, page_url,
    resource_id, resource_name, resource_url, credit_name,
    cast(source_available_through as date) as source_available_through,
    url, sha256, bytes, media_type,
    cast(retrieved_at as timestamptz) as retrieved_at
from {{ ref('raw_files') }}
