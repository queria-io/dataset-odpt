{# フィードの一覧（ckan.odpt.org のデータカタログ）と取得したファイルの記録。pipelines/odpt.py が data/feeds.parquet に書く #}

select * from read_parquet('data/feeds.parquet')
