"""Run the SQL analysis and build the charts.

Run build_db.py first.

Outputs
  outputs/csv/*.csv   one table per query
  charts/*.png        six charts used in the report
"""
import re
import sqlite3
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent
DB = ROOT / "data" / "maven_toys.db"
SQL_FILE = ROOT / "sql" / "queries.sql"
CSV_DIR = ROOT / "outputs" / "csv"
CHART_DIR = ROOT / "charts"

INK = "#1f2d3d"
ACCENT = "#2e7d8f"
ACCENT_2 = "#e08a3c"
MUTED = "#9aa7b4"
GRID = "#dfe3e8"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK,
        "text.color": INK,
        "xtick.color": INK,
        "ytick.color": INK,
        "axes.titlesize": 13,
        "axes.labelsize": 10,
        "figure.dpi": 160,
    }
)


def load_blocks(path: Path):
    text = path.read_text()
    blocks = re.split(r"^-- name: ", text, flags=re.M)[1:]
    out = []
    for block in blocks:
        name = block.splitlines()[0].strip()
        body = "\n".join(
            line for line in block.splitlines()[1:] if not line.strip().startswith("--")
        ).strip()
        out.append((name, body))
    return out


def tidy(ax, title, subtitle=None, grid_axis="y"):
    ax.set_title("")
    ax.text(0, 1.10 if subtitle else 1.03, title, transform=ax.transAxes,
            fontsize=13, fontweight="bold", ha="left", va="bottom")
    if subtitle:
        ax.text(0, 1.035, subtitle, transform=ax.transAxes, fontsize=9,
                color="#5b6b7c", ha="left", va="bottom")
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, linewidth=0.8)
        ax.set_axisbelow(True)


def main() -> None:
    CSV_DIR.mkdir(parents=True, exist_ok=True)
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)

    r = {}
    for name, sql in load_blocks(SQL_FILE):
        df = pd.read_sql(sql, con)
        df.to_csv(CSV_DIR / f"{name}.csv", index=False)
        r[name] = df

    # ---- chart 1: monthly revenue ----
    m = r["monthly_revenue"].copy()
    fig, ax = plt.subplots(figsize=(10, 5.5))
    for year, color, label in [("2022", ACCENT, "2022"), ("2023", ACCENT_2, "2023 (to 30 Sep)")]:
        part = m[m["year"] == year]
        ax.plot(part["month"].astype(int), part["revenue"] / 1000, marker="o", markersize=4,
                color=color, linewidth=2.2, label=label)
    dec = m[(m["year"] == "2022") & (m["month"] == "12")]["revenue"].iloc[0] / 1000
    ax.annotate(f"December 2022\n${dec:,.0f}k", xy=(12, dec), xytext=(9.4, dec + 60),
                fontsize=9, color=INK, arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.set_xticks(range(1, 13))
    ax.set_xticklabels(["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_ylabel("Revenue ($000)")
    ax.legend(frameon=False, loc="upper left")
    tidy(ax, "Sales peak in December, and 2023 runs ahead of 2022",
         "Monthly revenue, 829,262 sales lines, 1 Jan 2022 - 30 Sep 2023")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "01_monthly_revenue.png", bbox_inches="tight")
    plt.close(fig)

    # ---- chart 2: revenue share vs profit share by category ----
    cat = r["category_performance"].sort_values("revenue_share_pct")
    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    y = range(len(cat))
    ax.hlines(y, cat["revenue_share_pct"], cat["profit_share_pct"], color=GRID, linewidth=3, zorder=1)
    ax.scatter(cat["revenue_share_pct"], y, s=110, color=ACCENT, zorder=3, label="share of revenue")
    ax.scatter(cat["profit_share_pct"], y, s=110, color=ACCENT_2, zorder=3, label="share of profit")
    for i, row in enumerate(cat.itertuples()):
        ax.text(max(row.revenue_share_pct, row.profit_share_pct) + 0.8, i,
                f"{row.margin_pct:.0f}% margin", va="center", fontsize=9, color="#5b6b7c")
    ax.set_yticks(list(y), cat["category"])
    ax.set_xlabel("Share of total (%)")
    ax.set_xlim(0, max(cat["profit_share_pct"].max(), cat["revenue_share_pct"].max()) + 8)
    ax.legend(frameon=False, loc="lower right")
    tidy(ax, "Revenue share and profit share pull apart by category",
         "Share of revenue vs share of gross profit by category, 2022 - Sep 2023", grid_axis="x")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "02_category_mix.png", bbox_inches="tight")
    plt.close(fig)

    # ---- chart 3: location type ----
    loc = r["location_type_performance"].sort_values("revenue_per_store")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 5))
    ax1.barh(loc["location_type"], loc["revenue_per_store"] / 1000, color=ACCENT, height=0.6)
    ax1.set_title("Revenue per store ($000)", loc="left", fontweight="bold", fontsize=11)
    for side in ("top", "right"):
        ax1.spines[side].set_visible(False)
    ax1.grid(axis="x", color=GRID, linewidth=0.8)
    ax1.set_axisbelow(True)
    ax1.set_xlim(0, loc["revenue_per_store"].max() / 1000 * 1.25)
    for y, (v, n) in enumerate(zip(loc["revenue_per_store"], loc["stores"])):
        ax1.text(v / 1000 + 6, y, f"${v/1000:,.0f}k  ({n} stores)", va="center", fontsize=9)

    ax2.barh(loc["location_type"], loc["margin_pct"], color=ACCENT_2, height=0.6)
    ax2.set_title("Gross margin (%)", loc="left", fontweight="bold", fontsize=11)
    for side in ("top", "right"):
        ax2.spines[side].set_visible(False)
    ax2.grid(axis="x", color=GRID, linewidth=0.8)
    ax2.set_axisbelow(True)
    ax2.set_xlim(0, loc["margin_pct"].max() * 1.2)
    for y, v in enumerate(loc["margin_pct"]):
        ax2.text(v + 0.4, y, f"{v:.1f}%", va="center", fontsize=9)

    fig.suptitle("Three airport stores outsell everything else", x=0.012, ha="left",
                 fontsize=13, fontweight="bold", y=0.99)
    fig.text(0.012, 0.935, "Revenue per store and gross margin by location type, 50 stores",
             fontsize=9, color="#5b6b7c")
    fig.tight_layout(rect=[0, 0, 1, 0.90])
    fig.savefig(CHART_DIR / "03_location_type.png", bbox_inches="tight")
    plt.close(fig)

    # ---- chart 4: day of week ----
    dow = r["day_of_week"]
    fig, ax = plt.subplots(figsize=(9, 5))
    colors = [ACCENT_2 if d in ("Fri", "Sat") else ACCENT for d in dow["day"]]
    ax.bar(dow["day"], dow["avg_daily_revenue"] / 1000, color=colors, width=0.62)
    for x, v in enumerate(dow["avg_daily_revenue"]):
        ax.text(x, v / 1000 + 0.6, f"${v/1000:.0f}k", ha="center", fontsize=9)
    ax.set_ylabel("Average revenue per trading day ($000)")
    fri, mon = dow.set_index("day").loc["Fri", "avg_daily_revenue"], dow.set_index("day").loc["Mon", "avg_daily_revenue"]
    tidy(ax, "Friday and Saturday carry the week",
         f"Average daily revenue over 638 trading days; Friday is {fri/mon:.1f}x a Monday")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "04_day_of_week.png", bbox_inches="tight")
    plt.close(fig)

    # ---- chart 5: product Pareto ----
    prod = r["product_pareto"]
    fig, ax = plt.subplots(figsize=(10, 5.5))
    ax.bar(range(len(prod)), prod["revenue_share_pct"], color=ACCENT, width=0.7)
    ax.set_ylabel("Share of revenue (%)")
    ax.set_xlabel("Products, ranked by revenue")
    ax.set_xticks([])
    ax2 = ax.twinx()
    ax2.plot(range(len(prod)), prod["cumulative_share_pct"], color=ACCENT_2, linewidth=2.2)
    ax2.set_ylabel("Cumulative share (%)", color=ACCENT_2)
    ax2.set_ylim(0, 105)
    ax2.axhline(50, color=MUTED, linestyle="--", linewidth=1)
    half = int((prod["cumulative_share_pct"] < 50).sum()) + 1
    ax2.annotate(f"{half} of 35 products = 50% of revenue",
                 xy=(half - 1, 50), xytext=(half + 2, 62), fontsize=9,
                 arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.8))
    for side in ("top",):
        ax.spines[side].set_visible(False)
        ax2.spines[side].set_visible(False)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    tidy(ax, "A short head carries the range",
         "Product revenue share and cumulative share, 35 products")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "05_product_pareto.png", bbox_inches="tight")
    plt.close(fig)

    # ---- chart 6: stockout exposure ----
    so = r["stockout_pairs"].head(10).sort_values("weekly_revenue_at_risk").copy()
    so["label"] = (
        so["store_name"].str.replace("Maven Toys ", "", regex=False)
        + " - " + so["product_name"]
    )
    summ = r["stockout_summary"].iloc[0]
    fig, ax = plt.subplots(figsize=(9.5, 5.5))
    ax.barh(so["label"], so["weekly_revenue_at_risk"], color=ACCENT, height=0.62)
    ax.set_xlabel("Modelled revenue at risk per week ($)")
    for y, v in enumerate(so["weekly_revenue_at_risk"]):
        ax.text(v + 6, y, f"${v:,.0f}", va="center", fontsize=9)
    ax.set_xlim(0, so["weekly_revenue_at_risk"].max() * 1.22)
    pct = 100 * summ["weekly_revenue_at_risk"] / summ["avg_weekly_revenue"]
    tidy(ax, "Modelled out-of-stock exposure",
         f"The {int(summ['out_of_stock_pairs'])} out-of-stock store-product pairs model at "
         f"${summ['weekly_revenue_at_risk']:,.0f} a week, about {pct:.0f}% of an average week (upper bound)",
         grid_axis="x")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "06_stockouts.png", bbox_inches="tight")
    plt.close(fig)

    con.close()
    print("wrote:")
    for p in sorted(CSV_DIR.glob("*.csv")):
        print(f"  {p.relative_to(ROOT)}")
    for p in sorted(CHART_DIR.glob("*.png")):
        print(f"  {p.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
