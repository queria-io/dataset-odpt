{# GTFS の日付（YYYYMMDD）を DATE にする。読めない値は NULL #}
{% macro gtfs_date(column) -%}
    try_strptime({{ column }}, '%Y%m%d')::date
{%- endmacro %}

{# GTFS の時刻（H:MM:SS）を運行日の 0 時からの秒にする。24 時を超える時刻（25:10:00 など）もそのまま数える #}
{% macro gtfs_seconds(column) -%}
    case when regexp_full_match({{ column }}, '\d{1,2}:\d{2}:\d{2}') then
        cast(split_part({{ column }}, ':', 1) as integer) * 3600
        + cast(split_part({{ column }}, ':', 2) as integer) * 60
        + cast(split_part({{ column }}, ':', 3) as integer)
    end
{%- endmacro %}
