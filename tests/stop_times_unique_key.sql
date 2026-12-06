-- 1 便の中で停車の順番は重ならない
select organization_id, feed_id, trip_id, stop_sequence from {{ ref('stop_times') }} group by all having count(*) > 1
