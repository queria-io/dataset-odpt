-- 時刻が読めない停車は 1% 未満。GTFS では途中の停車の時刻を省けるので、0 にはならない。
-- GTFS-Flex の停車は時刻の代わりに乗降できる時間帯を持つので、標柱のある停車（stop_id が空でない行）だけを数える
select count(*) filter (where departure_seconds is null) as missing, count(*) as total
from {{ ref('stop_times') }}
where stop_id is not null
having missing > total / 100
