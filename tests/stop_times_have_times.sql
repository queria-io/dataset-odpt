-- 時刻が読めない停車は 1% 未満。GTFS では途中の停車の時刻を省けるので、0 にはならない
select count(*) filter (where departure_seconds is null) as missing, count(*) as total
from {{ ref('stop_times') }}
having missing > total / 100
