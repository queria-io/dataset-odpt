{# シェアサイクルの車両の種類。1 行が 1 システムの 1 種類。ドコモ・バイクシェアは公開していない #}

select
    t.*,
    s.page_url as source_url
from {{ ref('stg_vehicle_types') }} as t
join {{ ref('stg_systems') }} as s using (system_id)
order by system_id, vehicle_type_id
