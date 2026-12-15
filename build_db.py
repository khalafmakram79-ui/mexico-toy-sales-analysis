"""Clean the raw tables and load them into SQLite.

Run fetch_data.py first.

Output
  data/maven_toys.db
    sales      one row per sale line, with revenue, cost and profit
    products   product, category, unit cost and unit price
    stores     store, city, location type and opening date
    inventory  stock on hand per store x product (snapshot, undated in the source)
    calendar   one row per date in the sales window
"""
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
RAW = ROOT / "data" / "raw"
DB = ROOT / "data" / "maven_toys.db"


def money(series: pd.Series) -> pd.Series:
    """'$9.99 ' -> 9.99"""
    return pd.to_numeric(series.astype(str).str.replace(r"[$,]", "", regex=True).str.strip(), errors="coerce")


def main() -> None:
    sales = pd.read_csv(RAW / "sales.csv", parse_dates=["Date"])
    products = pd.read_csv(RAW / "products.csv")
    stores = pd.read_csv(RAW / "stores.csv", parse_dates=["Store_Open_Date"])
    inventory = pd.read_csv(RAW / "inventory.csv")

    products["Product_Cost"] = money(products["Product_Cost"])
    products["Product_Price"] = money(products["Product_Price"])

    sales["Date"] = sales["Date"].dt.strftime("%Y-%m-%d")
    stores["Store_Open_Date"] = stores["Store_Open_Date"].dt.strftime("%Y-%m-%d")

    sales = sales.rename(
        columns={
            "Sale_ID": "sale_id",
            "Date": "date",
            "Store_ID": "store_id",
            "Product_ID": "product_id",
            "Units": "units",
        }
    )
    products = products.rename(
        columns={
            "Product_ID": "product_id",
            "Product_Name": "product_name",
            "Product_Category": "category",
            "Product_Cost": "unit_cost",
            "Product_Price": "unit_price",
        }
    )
    stores = stores.rename(
        columns={
            "Store_ID": "store_id",
            "Store_Name": "store_name",
            "Store_City": "city",
            "Store_Location": "location_type",
            "Store_Open_Date": "open_date",
        }
    )
    inventory = inventory.rename(
        columns={"Store_ID": "store_id", "Product_ID": "product_id", "Stock_On_Hand": "stock_on_hand"}
    )

    sales = sales.merge(products[["product_id", "unit_price", "unit_cost"]], on="product_id", how="left")
    sales["revenue"] = (sales["units"] * sales["unit_price"]).round(2)
    sales["cost"] = (sales["units"] * sales["unit_cost"]).round(2)
    sales["profit"] = (sales["revenue"] - sales["cost"]).round(2)

    calendar = pd.DataFrame({"date": pd.date_range(sales["date"].min(), sales["date"].max(), freq="D")})
    calendar["year"] = calendar["date"].dt.year
    calendar["month"] = calendar["date"].dt.month
    calendar["month_name"] = calendar["date"].dt.strftime("%b")
    calendar["day_of_week"] = calendar["date"].dt.day_name()
    calendar["is_weekend"] = calendar["date"].dt.dayofweek.isin([5, 6]).astype(int)

    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists():
        DB.unlink()
    con = sqlite3.connect(DB)
    for name, df in [
        ("sales", sales),
        ("products", products),
        ("stores", stores),
        ("inventory", inventory),
        ("calendar", calendar),
    ]:
        df.to_sql(name, con, index=False)
    con.execute("CREATE INDEX idx_sales_date ON sales(date)")
    con.execute("CREATE INDEX idx_sales_store ON sales(store_id)")
    con.execute("CREATE INDEX idx_sales_product ON sales(product_id)")
    con.commit()

    print(f"sales:     {len(sales):,} lines, {sales['date'].min()} to {sales['date'].max()}")
    print(f"revenue:   ${sales['revenue'].sum():,.0f}")
    print(f"profit:    ${sales['profit'].sum():,.0f}")
    print(f"products:  {len(products)}  stores: {len(stores)}  inventory rows: {len(inventory):,}")
    print(f"database -> {DB}")
    con.close()


if __name__ == "__main__":
    main()
