{# GBFS の vehicle_types。pipelines/gbfs.py が取得した時点の行を data/gbfs/vehicle_types.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gbfs/vehicle_types.parquet')
