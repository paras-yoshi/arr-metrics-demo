-- How ARR moved each month: new, expansion, contraction, churn.
with changes as (
    select
        month_start,
        account_id,
        arr_usd,
        lag(arr_usd) over (partition by account_id order by month_start) as prior_arr_usd
    from {{ ref('fct_arr_monthly') }}
)
select
    month_start,
    sum(prior_arr_usd) as opening_arr_usd,
    sum(case when prior_arr_usd = 0 then arr_usd else 0 end) as new_arr_usd,
    sum(case when prior_arr_usd > 0 and arr_usd > prior_arr_usd
             then arr_usd - prior_arr_usd else 0 end) as expansion_arr_usd,
    sum(case when arr_usd > 0 and arr_usd < prior_arr_usd
             then arr_usd - prior_arr_usd else 0 end) as contraction_arr_usd,
    sum(case when prior_arr_usd > 0 and arr_usd = 0
             then -prior_arr_usd else 0 end) as churned_arr_usd,
    sum(arr_usd) as closing_arr_usd
from changes
where prior_arr_usd is not null
group by 1
