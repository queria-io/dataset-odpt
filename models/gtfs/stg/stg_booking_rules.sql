select
    organization_id, feed_id, booking_rule_id,
    try_cast(booking_type as integer) as booking_type,
    try_cast(prior_notice_duration_min as integer) as prior_notice_duration_min,
    try_cast(prior_notice_duration_max as integer) as prior_notice_duration_max,
    try_cast(prior_notice_last_day as integer) as prior_notice_last_day,
    prior_notice_last_time,
    try_cast(prior_notice_start_day as integer) as prior_notice_start_day,
    prior_notice_start_time, prior_notice_service_id,
    message, pickup_message, drop_off_message, phone_number, info_url, booking_url
from {{ ref('raw_booking_rules') }}
