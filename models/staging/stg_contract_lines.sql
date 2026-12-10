-- One row per contract line, typed and renamed. Business rules live downstream.
select
    line_id,
    account_id,
    product_type,
    cast(booked_date as date)        as booked_date,
    cast(start_date as date)         as start_date,
    cast(end_date as date)           as end_date,
    cast(contract_value_usd as numeric(18, 2)) as contract_value_usd
from {{ ref('raw_contract_lines') }}
