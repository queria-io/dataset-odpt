select
    organization_id, feed_id, fare_id, agency_id,
    try_cast(price as double) as price,
    currency_type,
    try_cast(payment_method as integer) as payment_method,
    try_cast(transfers as integer) as transfers,
    try_cast(transfer_duration as integer) as transfer_duration
from {{ ref('raw_fare_attributes') }}
