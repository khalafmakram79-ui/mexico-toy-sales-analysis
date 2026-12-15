# Mexico toy sales: profit mix, seasonality, and what the empty shelves are worth

Practice portfolio project on public data. The dataset is Maven Analytics'
["Mexico Toy Sales"](https://mavenanalytics.io/data-playground/mexico-toy-sales)
from the Maven Data Playground: sales, product, store and inventory tables for
Maven Toys, a fictitious Mexican toy-store chain. 829,262 sales lines from
1 Jan 2022 to 30 Sep 2023, across 50 stores and 35 products, $14.44m of revenue
and $4.01m of gross profit at a 27.8% margin.

The chain is fictional, so nothing here is a real business result. What the data
does support is a full retail analysis: where the profit sits, when the tills
ring, and how much money is really tied up in stock.

---

## 1. Revenue grew faster than profit

2023 was tracking well ahead of 2022. Like for like, January to September:

| | Jan-Sep 2022 | Jan-Sep 2023 | Change |
|---|---|---|---|
| Revenue | $5,320,116 | $6,962,074 | +30.9% |
| Units | 384,415 | 541,073 | +40.7% |
| Revenue per unit | $13.84 | $12.87 | -7.0% |
| Gross margin | 29.5% | 26.2% | -3.3 pts |

The chain sold 41% more units but collected 7% less per unit, and margin fell by
3.3 points. Two readings fit the numbers: a shift toward cheaper items, or more
discounting. This dataset cannot separate them. Either way, more revenue came
with proportionally less profit.

## 2. Toys bring in the money, Electronics bring in the margin

| Category | Revenue | Share of revenue | Margin | Share of profit |
|---|---|---|---|---|
| Toys | $5,093,241 | 35.3% | 21.2% | 26.9% |
| Art & Crafts | $2,705,364 | 18.7% | 27.8% | 18.8% |
| Electronics | $2,246,771 | 15.6% | 44.6% | 24.9% |
| Games | $2,226,836 | 15.4% | 30.3% | 16.8% |
| Sports & Outdoors | $2,172,360 | 15.0% | 23.3% | 12.6% |

Toys are the biggest seller and the thinnest margin: 35% of revenue but 21%
margin. Electronics sell less than half as much and earn almost as much profit,
at 45% margin. Sports & Outdoors is the weak spot: 15% of revenue, 12.6% of
profit.

## 3. Three airport stores beat twenty-nine downtown ones

| Location type | Stores | Revenue | Revenue per store | Margin |
|---|---|---|---|---|
| Airport | 3 | $1,289,723 | $429,908 | 29.3% |
| Downtown | 29 | $8,219,596 | $283,434 | 27.4% |
| Residential | 6 | $1,656,114 | $276,019 | 27.8% |
| Commercial | 12 | $3,279,140 | $273,262 | 28.3% |

The three airport stores take 8.9% of chain revenue, earn 52% more per store
than a downtown shop, and run the best margin of any location type. If the chain
were choosing where to open the next store, that is the pattern to test.

Store-level spread is wide: the top store (Ciudad de Mexico 2, airport) took
$554,553 against $206,055 for the weakest, a 2.7x gap. How long a store has been
open does not explain it: the correlation between years open and revenue is
-0.05.

## 4. Friday and Saturday carry the week, December carries the year

Average revenue per trading day runs from $16,826 on Monday to $31,089 on
Saturday. Friday is 1.8 times a Monday, and Sunday drops back to $19,228. Staffing
and stock should follow that curve, not the calendar week.

The year peaks in December: $877,204 in December 2022, 79% above the August 2022
trough of $489,423.

## 5. Six products carry half the revenue

Six of the 35 products account for 50% of revenue. Lego Bricks alone is
$2,388,883, 16.5% of the chain's revenue. At the other end, Uno Card Game brings
in $21,653 across 21 months. A single bestseller going out of stock matters more
than the whole tail.

## 6. Inventory: a modelled view of out-of-stock exposure

The snapshot holds 29,742 units worth $300,210 at cost, spread over 1,593 store
by product pairs.

| Position | Pairs | Units | Value at cost |
|---|---|---|---|
| Out of stock | 77 | 0 | $0 |
| No recent sales | 93 | 1,349 | $16,657 |
| Under 14 days of supply | 556 | 6,771 | $68,810 |
| 14-45 days | 554 | 13,513 | $131,159 |
| 45-120 days | 229 | 5,837 | $60,217 |
| Over 120 days | 84 | 2,272 | $23,367 |

77 store-product pairs are empty on the shelf. Every one of them sold in the last
90 days, so none is dead stock. Modelled at their own recent run rate, those gaps
represent about **$6,783 a week of sales**, roughly 4% of an average week's
revenue. That figure is a model, not a measurement: it assumes every customer who
found an empty shelf bought nothing else. Small either way, and concentrated on a
short list of products (Dino Egg and Animal Figures repeat).

The quieter number is the other end. 84 pairs hold more than 120 days of supply
and 93 pairs have not sold at all in the last 90 days, together about $40,000 of
cash sitting on shelves.

## Recommendations

1. **Re-stock the 77 empty pairs first**, starting with the Dino Egg and Animal
   Figures lines, since the demand is already proven.
2. **Fix the margin slide.** Growth came from cheaper units. Check whether the
   volume is coming from discounted Toys, and price the tail (Uno, Dominoes,
   Playfoam) to stop it dragging.
3. **Put the next store in an airport or travel location**, and study why those
   three stores outperform before assuming it is the location alone.
4. **Staff and stock to the Friday and Saturday curve**, and plan the December
   peak by October.

## Method

1. `fetch_data.py` downloads the four tables and checks row counts.
2. `build_db.py` joins products onto sales, calculates revenue, cost and profit
   per line, builds a date table, and loads everything into SQLite.
3. `sql/queries.sql` holds 13 named queries, run by `analyse.py`.
4. `analyse.py` writes one CSV per query and draws the six charts.
5. `powerbi/` holds the star-schema layout and the DAX measures for the same
   analysis in Power BI.

Stock velocity for the inventory work is the last 90 days of sales (2 July to
30 September 2023) divided by 90. Days of supply is stock on hand divided by that
daily rate.

## Limitations

- **The chain is fictitious.** Maven Toys does not exist. The patterns are real
  analysis of the data, not a finding about a real retailer.
- **The inventory table is a single undated snapshot.** I treat it as the
  position at the end of the sales window (30 Sep 2023). If it was taken on a
  different day, the days-of-supply figures shift.
- **Revenue at risk assumes no substitute purchase.** A customer who finds the
  shelf empty may buy another toy. The $6,783 a week is an upper bound on the
  gap, not a lost-profit figure.
- **Store age is measured in whole years** from the opening date, which is
  coarse for a correlation.
