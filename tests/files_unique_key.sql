-- 需要情報のファイルは、フィードごとに 1 つ
select organization_id, feed_id from {{ ref('files') }} group by all having count(*) > 1
