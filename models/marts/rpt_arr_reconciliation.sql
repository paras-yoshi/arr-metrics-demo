-- Explains, step by step, why two teams report different "ARR" for the same month.
with params as (
    select
        cast('{{ var("as_of_month") }}' as date) as month_start,
        cast({{ dbt.dateadd('day', -1, dbt.dateadd('month', 1, "cast('" ~ var('as_of_month') ~ "' as date)")) }} as date) as month_end
),
lines as (
    select
        l.*,
        l.start_date <= p.month_start and l.end_date >= p.month_start as is_live,
        l.start_date > p.month_end and l.booked_date <= p.month_end as is_signed_not_started
    from {{ ref('int_contract_lines') }} as l
    cross join params as p
),
totals as (
    select
        sum(case when is_live and is_recurring then annualised_value_usd else 0 end) as governed,
        sum(case when is_live and product_type = 'credits' then annualised_value_usd else 0 end) as credits,
        sum(case when is_live and product_type = 'professional_services' then annualised_value_usd else 0 end) as services,
        sum(case when is_signed_not_started then annualised_value_usd else 0 end) as not_started,
        -- the two "legacy" numbers, calculated independently of the lines above
        sum(case when is_live then annualised_value_usd else 0 end) as finance_run_rate,
        sum(case when is_live or is_signed_not_started then annualised_value_usd else 0 end) as sales_signed
    from lines
)
select 1 as step, 'Sales view: everything signed and not expired' as item, sales_signed as amount_usd from totals
union all select 2, 'Remove: signed but not yet started', -not_started from totals
union all select 3, 'Finance view: revenue run-rate of everything live', finance_run_rate from totals
union all select 4, 'Remove: one-off professional services', -services from totals
union all select 5, 'Remove: consumption credits', -credits from totals
union all select 6, 'Governed ARR: live recurring subscriptions', governed from totals
