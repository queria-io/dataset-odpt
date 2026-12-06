-- route_id はフィードの中で一意
select organization_id, feed_id, route_id from {{ ref('routes') }} group by all having count(*) > 1
