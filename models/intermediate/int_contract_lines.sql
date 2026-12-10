-- Adds the annualised value and the single "is this recurring?" flag.
select
    l.*,
    p.is_recurring,
    l.contract_value_usd * 12.0
        / ({{ dbt.datediff('l.start_date', 'l.end_date', 'month') }} + 1) as annualised_value_usd
from {{ ref('stg_contract_lines') }} as l
left join {{ ref('product_types') }} as p
    on l.product_type = p.product_type
