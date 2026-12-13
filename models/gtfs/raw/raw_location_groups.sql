{# GTFS-Flex の location_groups.txt。pipelines/odpt.py が全フィードの行を data/gtfs/location_groups.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/location_groups.parquet')
