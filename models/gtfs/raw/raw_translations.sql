{# GTFS の translations.txt。pipelines/odpt.py が全フィードの行を data/gtfs/translations.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/translations.parquet')
