# Power BI model design

A star-schema design and the DAX measures for the same analysis as the SQL
version. This is a model design, not a built .pbix report: it describes the
tables, relationships, columns and measures, and the pages the report would have.

## Tables

| Table | Type | Rows | Notes |
|---|---|---|---|
| `sales` | fact | 829,262 | one row per sale line: date, store_id, product_id, units, revenue, cost, profit |
| `products` | dimension | 35 | product name, category, unit cost, unit price |
| `stores` | dimension | 50 | store name, city, location type, open date |
| `inventory` | fact (snapshot) | 1,593 | stock on hand per store x product |
| `calendar` | dimension | 638 | one row per date in the sales window |

## Relationships

```
products[product_id] 1 ── * sales[product_id]
stores[store_id]     1 ── * sales[store_id]
calendar[date]       1 ── * sales[date]

products[product_id] 1 ── * inventory[product_id]
stores[store_id]     1 ── * inventory[store_id]
```

Single direction, one-to-many, from each dimension to each fact. `calendar`
should be marked as the date table, with `calendar[date]` sorting and formatting
set to a proper date type.

## Columns to add in Power Query

- `sales[revenue] = [units] * products[unit_price]` (merge the price in, or let
  the model calculate it with the relationship in place)
- `sales[cost] = [units] * products[unit_cost]`
- `sales[profit] = [revenue] - [cost]`
- `calendar[month]`, `calendar[month_name]`, `calendar[day_of_week]`,
  `calendar[is_weekend]`
- `inventory[value_at_cost] = [stock_on_hand] * products[unit_cost]`

## Report pages

1. **Overview:** revenue, profit, margin %, units, with a monthly trend line and
   a category bar.
2. **Seasonality:** revenue by month across both years, average revenue by day
   of week, December highlighted.
3. **Stores:** revenue and margin by location type, a store ranking table, and
   revenue per store by city.
4. **Products:** Pareto chart of product revenue with the cumulative line, plus
   a table of the bottom 10 products by revenue.
5. **Inventory:** stock value at cost by category, days of supply distribution,
   and a table of the out-of-stock pairs with their recent run rate.
