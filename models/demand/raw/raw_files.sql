{# 需要情報のファイルの記録。pipelines/odpt.py が data/demand/files.parquet に書く #}

select * from read_parquet('data/demand/files.parquet')
