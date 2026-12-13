{# シェアサイクルのシステム（事業者の 1 つのサービス）。1 行が 1 システム #}

select
    system_id, organization_id, organization_name, name, short_name, operator, url, language, timezone,
    license, license_url, credit, terms_url, gbfs_version,
    page_url as source_url, gbfs_url as file_url, retrieved_at
from {{ ref('stg_systems') }}
order by system_id
