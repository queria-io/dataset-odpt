{# GTFS-Flex の booking_rules.txt。pipelines/odpt.py が全フィードの行を data/gtfs/booking_rules.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/booking_rules.parquet')
