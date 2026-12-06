-- stop_id はフィードの中で一意
select organization_id, feed_id, stop_id from {{ ref('stops') }} group by all having count(*) > 1
