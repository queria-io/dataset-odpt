{# GTFS の shapes.txt。pipelines/odpt.py が全フィードの行を data/gtfs/shapes.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gtfs/shapes.parquet')
