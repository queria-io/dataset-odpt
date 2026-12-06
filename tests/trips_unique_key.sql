-- trip_id はフィードの中で一意
select organization_id, feed_id, trip_id from {{ ref('trips') }} group by all having count(*) > 1
