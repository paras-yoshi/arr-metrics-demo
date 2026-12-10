-- The same line loaded twice under different IDs would double count ARR.
select account_id, product_type, start_date, end_date
from {{ ref('stg_contract_lines') }}
group by 1, 2, 3, 4
having count(*) > 1
