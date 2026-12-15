# Mexico Toy Sales: profit mix, seasonality and inventory health

A retail analysis of Maven Analytics' "Mexico Toy Sales" dataset: 829,262 sales
lines from a 50-store toy chain across 21 months, in SQL and Python, with a Power
BI model design and DAX measures for the same analysis.

Practice portfolio project on public data. See [REPORT.md](REPORT.md) for the
findings and the numbers behind them.

![Monthly revenue](charts/01_monthly_revenue.png)

## What the data is

Sales, products, stores and inventory for **Maven Toys**, a fictitious Mexican
toy-store chain: 50 stores, 35 products in 5 categories, 1 Jan 2022 to
30 Sep 2023, $14.44m revenue and $4.01m gross profit. Source:
[mavenanalytics.io/data-playground/mexico-toy-sales](https://mavenanalytics.io/data-playground/mexico-toy-sales),
part of Maven Analytics' Data Playground.

## Headline numbers

- **Revenue up 30.9% year on year, units up 40.7%, revenue per unit down 7.0%.**
  Growth came from volume, and gross margin fell from 29.5% to 26.2%.
- **Toys are 35.3% of revenue but only 21.2% margin. Electronics are 15.6% of
  revenue at 44.6% margin**, and earn almost the same profit.
- **Three airport stores earn 52% more per store than the 29 downtown ones**,
  at the best margin of any location type.
- **Friday and Saturday are 1.8x a Monday.** December 2022 peaked at $877,204.
- **Six of 35 products carry 50% of revenue.** Lego Bricks alone is 16.5%.
- **The 77 out-of-stock store-product pairs model at about $6,783 a week**
  of sales at their own recent run rate, roughly 4% of an average week, and that
  is an upper bound. 84 pairs also hold more than 120 days of supply.

| Chart | File |
|---|---|
| Monthly revenue, 2022 vs 2023 | `charts/01_monthly_revenue.png` |
| Revenue vs profit share by category | `charts/02_category_mix.png` |
| Revenue per store and margin by location type | `charts/03_location_type.png` |
| Average revenue by day of week | `charts/04_day_of_week.png` |
| Product Pareto | `charts/05_product_pareto.png` |
| Out-of-stock exposure | `charts/06_stockouts.png` |

## How to run it

```bash
pip install -r requirements.txt
python fetch_data.py     # checks the four CSVs in data/raw (add --from-mirror to fetch a copy)
python build_db.py       # calculates revenue/cost/profit, builds data/maven_toys.db
python analyse.py        # runs sql/queries.sql, writes outputs/csv and charts
```

Python 3.10+, pandas, matplotlib. For the Power BI version, see `powerbi/`.

## Files

```
fetch_data.py          download + row-count check
build_db.py            revenue/cost/profit per line, date table, SQLite load
sql/queries.sql        13 named queries (mix, seasonality, inventory, stockouts)
analyse.py             runs the queries and draws the six charts
powerbi/model.md       star-schema layout for the Power BI report
powerbi/measures.dax   the DAX measures
outputs/csv/           one CSV per query
charts/                the six charts used in the report
REPORT.md              findings, method and limitations
```

## Method notes

- Revenue is units x unit price, cost is units x unit cost, profit is the
  difference, calculated per sales line.
- Stock velocity uses the last 90 days of sales (2 Jul to 30 Sep 2023). Days of
  supply is stock on hand divided by that daily rate.
- The inventory table is a single undated snapshot. It is treated as the
  position at the end of the sales window.

## Data, licence and attribution

- **Source:** [Mexico Toy Sales](https://mavenanalytics.io/data-playground/mexico-toy-sales),
Maven Analytics' Data Playground. Maven describes the chain as fictitious.
- **Licence:** public domain, as stated on the dataset page. The data may be
shared freely; it is kept out of this repository only to keep the repository
light.
- **How to get the data:** create a free Maven account, download the four tables
from the dataset page and put them in `data/raw/`. `fetch_data.py` reads those
files. Passing `--from-mirror` pulls a copy of the same tables from a third-party
repository instead, which is a convenience, not the official download. Row counts
are checked either way.

## Limitations

Maven Toys is a fictitious chain, so these are the patterns inside a synthetic
dataset, not a real retailer's results. The inventory snapshot has no date, and
the revenue-at-risk estimate assumes a customer who finds an empty shelf does not
buy a substitute.
