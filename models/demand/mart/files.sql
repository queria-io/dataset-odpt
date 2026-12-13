{# 需要情報のファイルの一覧。1 行が 1 ファイルで、feeds の同じ feed_id の時刻表に対応する #}

select
    organization_id, organization_name, feed_id, feed_name, license, license_url,
    resource_id, resource_name, resource_url, credit_name, source_available_through,
    page_url as source_url, url as file_url, sha256, bytes, media_type, retrieved_at
from {{ ref('stg_files') }}
order by organization_id, feed_id
