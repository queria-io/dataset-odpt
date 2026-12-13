select
    system_id, organization_id, organization_name, dataset_name, license, credit,
    page_url, gbfs_url, gbfs_version, name, short_name, operator, url, language, timezone,
    license_url, terms_url,
    cast(retrieved_at as timestamptz) as retrieved_at
from {{ ref('raw_systems') }}
