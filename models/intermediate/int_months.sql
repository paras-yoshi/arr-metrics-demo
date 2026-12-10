-- Month calendar up to the last closed month.
with recursive months as (
    select cast('2025-01-01' as date) as month_start
    union all
    select cast({{ dbt.dateadd('month', 1, 'month_start') }} as date)
    from months
    where month_start < cast('{{ var("as_of_month") }}' as date)
)
select month_start from months
