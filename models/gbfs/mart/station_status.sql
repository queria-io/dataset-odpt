{# ポートごとの空き台数の履歴。1 行が 1 システムの 1 ポートの 1 回の取得。
   取得した時点の行だけを作り、前の版の行には手を触れない。同じ取得（system_id と snapshot_at）を流し直したら、その取得の行を置き換える。
   行の中身は後から変わらない前提で積んでいる（取得元は、その時点の状態だけを返す） #}
{{ config(materialized='incremental', incremental_strategy='delete+insert', unique_key=['system_id', 'snapshot_at']) }}

select
    t.*,
    s.page_url as source_url
from {{ ref('stg_station_status') }} as t
join {{ ref('stg_systems') }} as s using (system_id)
order by system_id, snapshot_at, station_id
