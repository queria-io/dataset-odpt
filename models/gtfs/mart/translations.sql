{# 名前の読み・他言語。1 行が 1 項目の 1 言語（translations.txt） #}

select
    t.*,
    f.page_url as source_url,
    f.sha256 as source_sha256
from {{ ref('stg_translations') }} as t
join {{ ref('stg_feeds') }} as f using (organization_id, feed_id)
order by organization_id, feed_id, table_name, field_name, language, record_id, record_sub_id, field_value
