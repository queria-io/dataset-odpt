{# 名前の読み・他言語。1 行が 1 項目の 1 言語（translations.txt） #}

{{ gtfs_rows('translations', 'gtfs') }}
order by organization_id, feed_id, table_name, field_name, language, record_id, record_sub_id, field_value
