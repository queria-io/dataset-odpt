{# 事業者。1 行が 1 フィードの 1 事業者（agency.txt） #}

{{ gtfs_rows('agency', 'gtfs') }}
order by organization_id, feed_id, agency_id
