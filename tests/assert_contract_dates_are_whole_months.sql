-- The ARR logic assumes lines start on the 1st and end on a month end.
select * from {{ ref('stg_contract_lines') }}
where end_date < start_date
   or extract(day from start_date) <> 1
   or extract(day from {{ dbt.dateadd('day', 1, 'end_date') }}) <> 1
