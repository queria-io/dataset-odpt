{# GTFS-Flex の location_group_stops.txt。pipelines/odpt.py が全フィードの行を data/gtfs/location_group_stops.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/location_group_stops.parquet')
