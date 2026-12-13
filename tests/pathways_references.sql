-- 端点と階層は構内経路付き ZIP の停留所・階層を参照する
select p.organization_id, p.feed_id, p.pathway_id as id
from {{ ref('pathways_pathways') }} as p
left join {{ ref('pathways_stops') }} as a
    on (p.organization_id, p.feed_id, p.from_stop_id) = (a.organization_id, a.feed_id, a.stop_id)
left join {{ ref('pathways_stops') }} as b
    on (p.organization_id, p.feed_id, p.to_stop_id) = (b.organization_id, b.feed_id, b.stop_id)
where a.stop_id is null or b.stop_id is null

union all

select s.organization_id, s.feed_id, s.stop_id as id
from {{ ref('pathways_stops') }} as s
left join {{ ref('pathways_levels') }} as l using (organization_id, feed_id, level_id)
where s.level_id is not null and l.level_id is null

union all

select t.organization_id, t.feed_id, t.stop_id as id
from {{ ref('pathways_stop_times') }} as t
left join {{ ref('pathways_stops') }} as s using (organization_id, feed_id, stop_id)
where s.stop_id is null
