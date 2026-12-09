{# GTFS の transfers.txt。pipelines/odpt.py が全フィードの行を data/gtfs/transfers.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/transfers.parquet')
