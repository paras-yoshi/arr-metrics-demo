-- THE governed definition: annualised value of RECURRING lines that are LIVE in the month.
-- One row per account per month, including zeros so churn is visible.
with accounts as (
    select distinct account_id from {{ ref('int_contract_lines') }}
),
live as (
    select m.month_start, l.account_id, sum(l.annualised_value_usd) as arr_usd
    from {{ ref('int_months') }} as m
    inner join {{ ref('int_contract_lines') }} as l
        on  l.is_recurring
        and l.start_date <= m.month_start
        and l.end_date   >= m.month_start
    group by 1, 2
)
select
    m.month_start,
    a.account_id,
    coalesce(live.arr_usd, 0) as arr_usd
from {{ ref('int_months') }} as m
cross join accounts as a
left join live
    on live.month_start = m.month_start and live.account_id = a.account_id
