{# GBFS の stations。pipelines/gbfs.py が取得した時点の行を data/gbfs/stations.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/gbfs/stations.parquet')
