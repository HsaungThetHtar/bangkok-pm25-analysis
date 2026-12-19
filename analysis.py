"""When is Bangkok's air worst, and can we warn people a day ahead?

Data: World Air Quality Index (WAQI) daily history for Bangkok.
Steps: clean -> SQLite -> SQL questions -> charts -> next-day forecast -> dashboard file.
Run: python analysis.py
"""
import re
import sqlite3
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import precision_score, recall_score, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

HERE = Path(__file__).resolve().parent
BLUE, ORANGE, INK, GREY, RULE = "#257de0", "#f47230", "#191919", "#666666", "#cccccc"

# WAQI stores PM2.5 as a US EPA air quality index, not as ug/m3.
# Thailand's 24-hour limit, 37.5 ug/m3, falls at AQI 106 (it covers 37.3-37.7 ug/m3).
# A day at AQI 107 or more is clearly above the limit. This boundary is the same
# under the 2012 and 2024 EPA scales, so it does not depend on which one WAQI used.
OVER_LIMIT_AQI = 107


def load_clean():
    df = pd.read_csv(HERE / "data" / "bangkok-air-quality.csv", skipinitialspace=True)
    df.columns = df.columns.str.strip()
    df["date"] = pd.to_datetime(df["date"], format="%Y/%m/%d")
    for col in df.columns.drop("date"):
        df[col] = pd.to_numeric(df[col], errors="coerce")   # blank cells -> missing
    df = df.drop_duplicates("date").sort_values("date").reset_index(drop=True)
    df["year"], df["month"] = df["date"].dt.year, df["date"].dt.month
    df["weekday"] = df["date"].dt.strftime("%a")
    df["over_limit"] = np.where(df["pm25"].isna(), np.nan, (df["pm25"] >= OVER_LIMIT_AQI).astype(float))
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    return df


def run_sql(df):
    text = (HERE / "queries.sql").read_text()
    parts = re.split(r"-- name: (\w+)\n", text)[1:]
    with sqlite3.connect(HERE / "data" / "air.db") as db:
        df.to_sql("daily", db, index=False, if_exists="replace")
        return {name: pd.read_sql(q, db) for name, q in zip(parts[::2], parts[1::2])}


def forecast(df):
    """Predict whether TOMORROW will be over the limit, using only what is known today."""
    d = df.copy()
    d["target"] = d["over_limit"].shift(-1)
    d["pm25_3day"] = d["pm25"].rolling(3).mean()
    d["pm25_change"] = d["pm25"].diff()
    d["month_sin"] = np.sin(2 * np.pi * d["month"] / 12)
    d["month_cos"] = np.cos(2 * np.pi * d["month"] / 12)
    features = ["pm25", "pm25_3day", "pm25_change", "pm10", "month_sin", "month_cos"]
    d = d.dropna(subset=features + ["target"])

    # Split by time, never randomly: train on the past, test on later years.
    train, test = d[d["year"] <= 2022], d[d["year"].between(2023, 2024)]
    model = make_pipeline(StandardScaler(), LogisticRegression(class_weight="balanced", max_iter=1000))
    model.fit(train[features], train["target"])

    predictions = {
        "Baseline: tomorrow = today": test["over_limit"],
        "Logistic regression": model.predict(test[features]),
    }
    rows = [{"method": name,
             "precision": round(precision_score(test["target"], p), 2),
             "recall": round(recall_score(test["target"], p), 2),
             "f1": round(f1_score(test["target"], p), 2)}
            for name, p in predictions.items()]
    return pd.DataFrame(rows), len(train), len(test), int(test["target"].sum())


def style(ax, title, subtitle):
    ax.set_title(f"{title}\n", loc="left", color=INK, fontsize=12)
    ax.text(0, 1.02, subtitle, transform=ax.transAxes, color=GREY, fontsize=9)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.spines["bottom"].set_color(RULE)
    ax.tick_params(length=0, colors=GREY)


def charts(t):
    source = "Source: World Air Quality Index project, Bangkok daily data, 2017-2024"

    # 1. Heatmap: months x years
    grid = t["month_year"].pivot(index="year", columns="month", values="days_over_limit")
    fig, ax = plt.subplots(figsize=(9, 4.6))
    im = ax.imshow(grid, cmap="Blues", aspect="auto", vmin=0)
    ax.set_xticks(range(12), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_yticks(range(len(grid)), grid.index)
    for (i, j), v in np.ndenumerate(grid.values):
        if v > 0:
            ax.text(j, i, int(v), ha="center", va="center", fontsize=8,
                    color="white" if v > grid.values.max() * 0.55 else INK)
    style(ax, "Days above Thailand's PM2.5 limit, by month", "Darker = more days over 37.5 \u00b5g/m\u00b3. " + source)
    ax.spines["bottom"].set_visible(False)
    fig.tight_layout()
    fig.savefig(HERE / "charts" / "days_over_limit_heatmap.png", dpi=160)
    plt.close(fig)

    # 2. Days over the limit per year
    y = t["by_year"]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    ax.bar(y["year"].astype(str), y["days_over_limit"], width=0.6, color=BLUE)
    for x, v in zip(y["year"].astype(str), y["days_over_limit"]):
        ax.text(x, v + 1.5, int(v), ha="center", color=INK, fontsize=10)
    ax.set_yticks([])
    style(ax, "Days above Thailand's PM2.5 limit each year", source)
    fig.tight_layout()
    fig.savefig(HERE / "charts" / "days_over_limit_by_year.png", dpi=160)
    plt.close(fig)


def main():
    df = load_clean()
    print(f"Days in file: {len(df):,} ({df['date'].min()} to {df['date'].max()}), "
          f"days with PM2.5: {df['pm25'].notna().sum():,}")

    tables = run_sql(df)
    for name, table in tables.items():
        if name != "month_year":
            print(f"\n[{name}]\n{table.to_string(index=False)}")
    charts(tables)

    results, n_train, n_test, n_pos = forecast(df)
    print(f"\n[next-day forecast] trained on {n_train:,} days (to 2022), "
          f"tested on {n_test:,} days (2023-2024, {n_pos} over the limit)")
    print(results.to_string(index=False))
    results.to_csv(HERE / "forecast_results.csv", index=False)

    # A clean monthly table for a Power BI, Tableau or Excel dashboard
    tables["month_year"].to_csv(HERE / "data" / "monthly_for_dashboard.csv", index=False)


if __name__ == "__main__":
    main()
