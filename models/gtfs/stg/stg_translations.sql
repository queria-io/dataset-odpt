select * from {{ ref('raw_translations') }}
where table_name is not null and field_name is not null and language is not null
