{# GTFS の feed_info.txt。pipelines/odpt.py が全フィードの行を data/gtfs/feed_info.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/feed_info.parquet')
