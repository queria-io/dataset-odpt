-- 1 行が 1 フィード
select organization_id, feed_id from {{ ref('feeds') }} group by all having count(*) > 1
