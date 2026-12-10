"""Writes SYNTHETIC contract lines to seeds/raw_contract_lines.csv. No real company data."""
import csv, random
from datetime import date, timedelta

random.seed(7)

def add_months(d, n):
    y, m = divmod(d.month - 1 + n, 12)
    return date(d.year + y, m + 1, 1)

LAST_BOOKING = date(2026, 11, 30)
rows = []

def line(account, product, start, months, value, booked=None):
    booked = booked or start - timedelta(days=random.randint(5, 25))
    if booked > LAST_BOOKING:
        return
    rows.append([f"L{len(rows)+1:04d}", f"A{account:03d}", product, booked,
                 start, add_months(start, months) - timedelta(days=1), value])

for acc in range(1, 81):
    start = add_months(date(2024, 6, 1), random.randint(0, 28))
    platform = random.randrange(24000, 120001, 6000)
    seats = random.choice([0, 6000, 12000, 18000])
    if random.random() < 0.6:
        line(acc, "professional_services", start, 3, random.choice([9000, 15000, 24000]))
    while start <= date(2027, 1, 1):
        line(acc, "platform", start, 12, platform)
        if seats:
            line(acc, "seat_addon", start, 12, seats)
        if random.random() < 0.35:
            line(acc, "data_pack", start, 12, random.choice([6000, 12000]))
        if random.random() < 0.4:
            line(acc, "credits", add_months(start, random.randint(0, 6)), 6, random.choice([6000, 12000, 18000]))
        start = add_months(start, 12)
        outcome = random.random()
        if outcome < 0.12:      # churn at renewal
            break
        if outcome < 0.45:      # expansion
            platform += random.choice([6000, 12000, 24000])
            seats += random.choice([0, 6000])
        elif outcome < 0.60:    # contraction
            platform = max(18000, platform - random.choice([6000, 12000]))
            seats = max(0, seats - 6000)

with open("seeds/raw_contract_lines.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["line_id", "account_id", "product_type", "booked_date",
                "start_date", "end_date", "contract_value_usd"])
    w.writerows(rows)
print(len(rows), "synthetic contract lines")
