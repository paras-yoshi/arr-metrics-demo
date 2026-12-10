"""Builds report.html from the dbt output tables."""
import csv, html as H
import duckdb

db = duckdb.connect("arr_demo.duckdb", read_only=True)
q = lambda sql: db.execute(sql).fetchall()
money = lambda v: f"{'-' if v < 0 else ''}${abs(v):,.0f}"

def table(head, rows):
    h = "".join(f"<th>{c}</th>" for c in head)
    b = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"

def sample(path, n=None):
    rows = list(csv.reader(open(path, encoding="utf-8")))
    return rows[0], rows[1:(n + 1) if n else None]
raw_head, raw_rows = sample("seeds/raw_contract_lines.csv", 4)
pt_head, pt_rows = sample("seeds/product_types.csv")
stg_sql = """select
    line_id,
    account_id,
    product_type,
    cast(start_date as date)  as start_date,
    cast(end_date as date)    as end_date,
    cast(contract_value_usd as numeric(18, 2)) as contract_value_usd
    -- ...
from {{ ref('raw_contract_lines') }}"""

int_sql = """select
    l.*,
    p.is_recurring,
    l.contract_value_usd * 12.0
        / (months_in_contract) as annualised_value_usd
from {{ ref('stg_contract_lines') }} as l
left join {{ ref('product_types') }} as p
    on l.product_type = p.product_type"""
int_rows = q("""select line_id, product_type, start_date, end_date, contract_value_usd, is_recurring, annualised_value_usd
                from int_contract_lines order by line_id limit 4""")
int_rows = [(a, b, c.isoformat(), d.isoformat(), money(e), str(f).lower(), money(g)) for a, b, c, d, e, f, g in int_rows]

arr_sql = """-- a line is live in a month if it has started and not yet ended
select m.month_start, l.account_id, sum(l.annualised_value_usd) as arr_usd
from {{ ref('int_months') }} as m
inner join {{ ref('int_contract_lines') }} as l
    on  l.is_recurring
    and l.start_date <= m.month_start
    and l.end_date   >= m.month_start
group by 1, 2"""
arr_rows = q("""
    select m.month_start, m.arr_usd,
           coalesce((select sum(l.annualised_value_usd) from int_contract_lines l
                     where l.account_id = m.account_id and l.start_date <= m.month_start
                       and l.end_date >= m.month_start), 0) as all_live
    from fct_arr_monthly m
    where m.account_id = 'A001' and m.month_start in
          ('2025-03-01','2025-04-01','2025-09-01','2025-10-01','2026-03-01','2026-04-01')
    order by 1""")
arr_rows = [("A001", r[0].strftime("%b %Y"), money(r[2]), money(r[1])) for r in arr_rows]

bridge_sql = """-- compare each account with its prior month
case when prior_arr_usd = 0 then arr_usd end                           as new_arr_usd,
case when prior_arr_usd > 0 and arr_usd > prior_arr_usd
     then arr_usd - prior_arr_usd end                                  as expansion_arr_usd,
case when arr_usd > 0 and arr_usd < prior_arr_usd
     then arr_usd - prior_arr_usd end                                  as contraction_arr_usd,
case when prior_arr_usd > 0 and arr_usd = 0 then -prior_arr_usd end    as churned_arr_usd"""
ex_month = "2026-09-01"
moves = q(f"""
    with c as (select account_id, month_start, arr_usd,
                      lag(arr_usd) over (partition by account_id order by month_start) as prior
               from fct_arr_monthly),
    t as (select account_id, prior, arr_usd,
                 case when prior = 0 then 'New'
                      when prior > 0 and arr_usd = 0 then 'Churn'
                      when arr_usd > prior then 'Expansion'
                      when arr_usd < prior then 'Contraction' end as movement
          from c where month_start = '{ex_month}' and prior is not null and arr_usd <> prior)
    select movement, account_id, prior, arr_usd, arr_usd - prior
    from (select *, row_number() over (partition by movement order by account_id) rn from t)
    where rn = 1
    order by case movement when 'New' then 1 when 'Expansion' then 2 when 'Contraction' then 3 else 4 end""")
move_rows = [(m, a, money(p_), money(c_), money(d_)) for m, a, p_, c_, d_ in moves]
b = q(f"select * from fct_arr_bridge where month_start = '{ex_month}'")[0]
bridge_ex = [("Sep 2026", *[money(v) for v in b[1:]])]


schema_snip = """  - name: stg_contract_lines
    columns:
      - name: line_id
        data_tests: [unique, not_null]
      - name: product_type
        data_tests:
          - relationships:       # every product type must exist in the seed
              arguments:
                to: ref('product_types')
                field: product_type"""
bridge_test = open("tests/assert_bridge_ties_out.sql", encoding="utf-8").read().strip()

rec = q("select item, amount_usd from rpt_arr_reconciliation order by step")
bridge = q("select * from fct_arr_bridge order by month_start desc limit 6")[::-1]
sales, finance, governed = rec[0][1], rec[2][1], rec[5][1]

html = f"""<!doctype html><meta charset="utf-8"><title>One ARR definition</title>
<style>body{{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:32px auto;padding:0 16px;color:#1d2330}}
table{{border-collapse:collapse;width:100%;margin:8px 0 24px}}td,th{{border-bottom:1px solid #ddd;padding:6px 8px;text-align:right}}
td:first-child,th:first-child{{text-align:left}}pre{{background:#f3f4f7;padding:10px 14px;border-radius:6px;overflow-x:auto;font-size:13px}}h1{{margin-bottom:20px}}h2{{margin:44px 0 12px}}p{{margin:12px 0}}
ol{{padding-left:22px}}ol>li{{margin-bottom:40px}}ol>li>p{{margin:10px 0}}p.lbl{{margin:20px 0 6px;color:#555;font-size:14px}}
pre{{margin:12px 0 20px}}li table{{font-size:13px;margin:6px 0 14px}}</style>
<h1>One month, three "ARR" numbers</h1>
<p>For November 2026, the Sales view says <b>{money(sales)}</b>, the Finance run-rate says <b>{money(finance)}</b>
and the governed definition says <b>{money(governed)}</b>.</p>
<h2>Why they differ</h2>
{table(["Step", "Amount"], [(i, money(a)) for i, a in rec])}
<h2>Proposed definition (to be agreed with Finance)</h2>
<p>ARR is the annualised value of recurring subscription lines that are live in the month.
Credits, professional services and signed-but-not-started contracts are reported separately.</p>
<h2>What moved ARR</h2>
{table(["Month", "Opening", "New", "Expansion", "Contraction", "Churn", "Closing"],
       [(r[0].strftime("%b %Y"), *[money(v) for v in r[1:]]) for r in bridge])}
<h2>How the solution is built</h2>
<p class="lbl">Code blocks are short excerpts of the real models, trimmed for reading. The full SQL is in the project.</p>
<ol>
<li><b>Load the raw data (seeds).</b> Contract lines and a small product-type list that says which products are recurring. This list is the one place the rule lives.
<p class="lbl">Example rows from <code>raw_contract_lines.csv</code>:</p>
{table(raw_head, raw_rows)}
<p class="lbl">Example rows from <code>product_types.csv</code>:</p>
{table(pt_head, pt_rows)}</li>
<li><b>Clean it (staging).</b> <code>stg_contract_lines</code> types the columns and gives one tidy row per contract line. No business rules here.
<pre>{H.escape(stg_sql, quote=False)}</pre></li>
<li><b>Apply the rule (intermediate).</b> <code>int_contract_lines</code> annualises each line and flags it as recurring or not, using the product-type list. A 6-month credits line worth $12,000 becomes $24,000 annualised, but is flagged not recurring.
<pre>{H.escape(int_sql, quote=False)}</pre>
<p class="lbl">Example output:</p>
{table(["line_id", "product_type", "start_date", "end_date", "contract_value", "is_recurring", "annualised_value"], int_rows)}</li>
<li><b>Calculate governed ARR (marts).</b> <code>fct_arr_monthly</code> gives ARR per account per month, counting only live recurring lines. A line is live in a month if it has started and not yet ended. Months with no live lines are kept as zero, so churn shows up.
<pre>{H.escape(arr_sql, quote=False)}</pre>
<p class="lbl">Example: account A001, from the lines above. Credits ended in Sep 2025 and the subscriptions ended in Mar 2026:</p>
{table(["account", "month", "all live lines", "governed ARR"], arr_rows)}</li>
<li><b>Explain the movement.</b> <code>fct_arr_bridge</code> splits each month's change into new, expansion, contraction and churn, by comparing each account with its prior month. Opening plus the four movements must equal closing.
<pre>{H.escape(bridge_sql, quote=False)}</pre>
<p class="lbl">Example: one account per movement type in Sep 2026:</p>
{table(["movement", "account", "Aug 2026 ARR", "Sep 2026 ARR", "change"], move_rows)}
<p class="lbl">Rolled up across all accounts for the month:</p>
{table(["Month", "Opening", "New", "Expansion", "Contraction", "Churn", "Closing"], bridge_ex)}</li>
<li><b>Reconcile the old numbers.</b> <code>rpt_arr_reconciliation</code> walks from the Sales number to the Finance number to governed ARR, one adjustment at a time. A test fails the build if the adjustments do not explain the gap.</li>
<li><b>Test it.</b> dbt tests check keys, product types, dates and duplicates, and confirm the bridge and the reconciliation add up. A failing test fails the build.
<p class="lbl">Generic tests, declared in <code>schema.yml</code>:</p>
<pre>{H.escape(schema_snip, quote=False)}</pre>
<p class="lbl">A singular test, <code>assert_bridge_ties_out.sql</code>. It returns the rows that break the rule, and any returned row is a failure:</p>
<pre>{H.escape(bridge_test, quote=False)}</pre></li>
</ol>
<h2>What I would do next in a real setting</h2>
<ul><li>Confirm the definition and edge cases (credits, ramps, early renewals, currency) with Finance.</li>
<li>Expose ARR through the semantic layer so Tableau and Hex use the same metric.</li>
<li>Run on Snowflake with CI, source freshness checks and an owner for each metric.</li></ul>
"""
open("report.html", "w", encoding="utf-8").write(html)
for item, amt in rec: print(f"{item:55} {money(amt)}")
for r in bridge: print(r[0], [money(v) for v in r[1:]])
