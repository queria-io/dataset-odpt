-- 同じ都営の便を通常の時刻表に二重計上しない
select gtfs.organization_id, gtfs.feed_id
from {{ ref('feeds') }} as gtfs
join {{ ref('pathways_feeds') }} as pathways
    on gtfs.resource_id = pathways.resource_id or gtfs.feed_id = pathways.feed_id
