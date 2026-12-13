-- 1 回の取得の中で、同じポートの行は重ならない
select system_id, snapshot_at, station_id from {{ ref('station_status') }} group by all having count(*) > 1
