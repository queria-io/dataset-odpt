{# GTFS の agency.txt。pipelines/odpt.py が全フィードの行を data/gtfs/agency.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/agency.parquet')
