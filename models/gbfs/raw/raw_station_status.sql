{# GBFS の station_status。pipelines/gbfs.py が取得した時点の行を data/gbfs/station_status.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gbfs/station_status.parquet')
