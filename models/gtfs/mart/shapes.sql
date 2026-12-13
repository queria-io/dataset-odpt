{# 運行経路の形。1 行が 1 経路の 1 点（shapes.txt） #}

{{ gtfs_rows('shapes', 'gtfs') }}
order by organization_id, feed_id, shape_id, shape_pt_sequence
