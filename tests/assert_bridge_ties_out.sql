-- Opening plus all movements must equal closing.
select * from {{ ref('fct_arr_bridge') }}
where abs(opening_arr_usd + new_arr_usd + expansion_arr_usd + contraction_arr_usd
          + churned_arr_usd - closing_arr_usd) > 0.01
