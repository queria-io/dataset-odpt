select
    organization_id, feed_id, feed_publisher_name, feed_publisher_url, feed_lang,
    {{ gtfs_date('feed_start_date') }} as feed_start_date,
    {{ gtfs_date('feed_end_date') }} as feed_end_date,
    feed_version, feed_contact_email, feed_contact_url
from {{ ref('raw_feed_info') }}
