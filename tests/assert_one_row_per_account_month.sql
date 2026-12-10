select account_id, month_start
from {{ ref('fct_arr_monthly') }}
group by 1, 2
having count(*) > 1
