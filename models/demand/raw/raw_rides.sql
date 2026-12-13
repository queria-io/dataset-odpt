{# 需要情報（1 回の乗車ごとの行）。pipelines/odpt.py が全ファイルの行を data/demand/rides.parquet に書く。値はすべて文字列 #}

select * from read_parquet('data/demand/rides.parquet')
