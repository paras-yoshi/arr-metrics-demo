-- Both legacy numbers must be fully explained by the adjustments.
with r as (
    select
        sum(case when step in (1, 2) then amount_usd else 0 end) as sales_walk,
        sum(case when step = 3 then amount_usd else 0 end) as finance,
        sum(case when step in (3, 4, 5) then amount_usd else 0 end) as finance_walk,
        sum(case when step = 6 then amount_usd else 0 end) as governed
    from {{ ref('rpt_arr_reconciliation') }}
)
select * from r
where abs(sales_walk - finance) > 0.01 or abs(finance_walk - governed) > 0.01
