import os
from pathlib import Path

import duckdb
import matplotlib

matplotlib.use("Agg")  # save plots to files (works in headless terminals)

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns


DB_PATH = Path("taxi_pipeline.duckdb")
DEFAULT_TABLE_NAME = "nyc_taxi"


def _pick_first(existing: set[str], candidates: list[str]) -> str | None:
    for c in candidates:
        if c in existing:
            return c
    return None


def main() -> None:
    if not DB_PATH.exists():
        raise SystemExit(
            f"Could not find `{DB_PATH}`. Run `python taxi_pipeline.py` first to create it."
        )

    con = duckdb.connect(str(DB_PATH))

    # Find the nyc_taxi table (dlt stores it in a schema like `taxi_data`).
    table_rows = con.execute(
        """
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_type='BASE TABLE' AND table_name=?
        ORDER BY (table_schema='taxi_data') DESC, table_schema, table_name
        """,
        [DEFAULT_TABLE_NAME],
    ).fetchall()
    if not table_rows:
        raise SystemExit(
            f"Could not find table `{DEFAULT_TABLE_NAME}` in `{DB_PATH}`. "
            "Try re-running `python taxi_pipeline.py`."
        )

    schema_name, table_name = table_rows[0]
    full_table = f'"{schema_name}"."{table_name}"'

    cols = con.execute(
        """
        SELECT column_name
        FROM information_schema.columns
        WHERE table_schema=? AND table_name=?
        ORDER BY ordinal_position
        """,
        [schema_name, table_name],
    ).fetchall()
    colset = {c[0] for c in cols}

    pickup_col = _pick_first(
        colset,
        [
            "trip_pickup_date_time",
            "trip_pickup_datetime",
            "pickup_datetime",
            "pickup_dt",
        ],
    )
    distance_col = _pick_first(colset, ["trip_distance", "distance"])
    total_col = _pick_first(colset, ["total_amt", "total_amount", "total"])
    fare_col = _pick_first(colset, ["fare_amt", "fare_amount", "fare"])
    vendor_col = _pick_first(colset, ["vendor_name", "vendor_id", "vendor"])

    missing = [k for k, v in {
        "pickup datetime": pickup_col,
        "trip distance": distance_col,
        "total amount": total_col,
    }.items() if v is None]
    if missing:
        raise SystemExit(
            "Could not locate expected columns in the table: "
            + ", ".join(missing)
            + f"\nFound columns: {sorted(colset)}"
        )

    select_cols: list[str] = [
        f"CAST({pickup_col} AS TIMESTAMP) AS pickup_ts",
        f"CAST({distance_col} AS DOUBLE) AS trip_distance",
        f"CAST({total_col} AS DOUBLE) AS total_amt",
    ]
    if fare_col:
        select_cols.append(f"CAST({fare_col} AS DOUBLE) AS fare_amt")
    if vendor_col:
        select_cols.append(f"CAST({vendor_col} AS VARCHAR) AS vendor_name")

    query = f"""
      SELECT {", ".join(select_cols)}
      FROM {full_table}
      WHERE {pickup_col} IS NOT NULL
        AND {distance_col} IS NOT NULL
        AND {total_col} IS NOT NULL
    """

    df = con.execute(query).df()
    if df.empty:
        raise SystemExit("Query returned 0 rows; nothing to visualize.")

    df["pickup_ts"] = pd.to_datetime(df["pickup_ts"], errors="coerce")
    df = df.dropna(subset=["pickup_ts", "trip_distance", "total_amt"])
    df["pickup_date"] = df["pickup_ts"].dt.date

    out_dir = Path("plots")
    out_dir.mkdir(exist_ok=True)

    # 1) Trips per day
    daily = (
        df.groupby("pickup_date", as_index=False)
        .agg(trips=("pickup_ts", "size"), avg_distance=("trip_distance", "mean"), avg_total=("total_amt", "mean"))
        .sort_values("pickup_date")
    )
    plt.figure(figsize=(10, 4))
    sns.lineplot(data=daily, x="pickup_date", y="trips")
    plt.title("Trips per day")
    plt.xlabel("Pickup date")
    plt.ylabel("Trips")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    p1 = out_dir / "trips_per_day.png"
    plt.savefig(p1, dpi=160)
    plt.close()

    # 2) Distributions
    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    sns.histplot(df["trip_distance"].clip(lower=0), bins=50, ax=axes[0])
    axes[0].set_title("Trip distance distribution")
    axes[0].set_xlabel("Trip distance")

    sns.histplot(df["total_amt"].clip(lower=0), bins=50, ax=axes[1])
    axes[1].set_title("Total amount distribution")
    axes[1].set_xlabel("Total amount")

    fig.tight_layout()
    p2 = out_dir / "distributions.png"
    fig.savefig(p2, dpi=160)
    plt.close(fig)

    # 3) Total vs distance (sample to keep it readable)
    sample_n = min(len(df), 5000)
    df_scatter = df.sample(sample_n, random_state=0) if len(df) > sample_n else df
    plt.figure(figsize=(6, 5))
    sns.scatterplot(
        data=df_scatter,
        x="trip_distance",
        y="total_amt",
        alpha=0.25,
        s=12,
        edgecolor=None,
    )
    plt.title("Total amount vs trip distance")
    plt.xlabel("Trip distance")
    plt.ylabel("Total amount")
    plt.tight_layout()
    p3 = out_dir / "total_vs_distance.png"
    plt.savefig(p3, dpi=160)
    plt.close()

    # Small console summary
    print(f"Read {len(df):,} rows from {schema_name}.{table_name}")  # noqa: T201
    print("Saved plots:")  # noqa: T201
    print(f"- {p1}")  # noqa: T201
    print(f"- {p2}")  # noqa: T201
    print(f"- {p3}")  # noqa: T201

    if "vendor_name" in df.columns:
        top_vendors = (
            df["vendor_name"]
            .fillna("UNKNOWN")
            .value_counts()
            .head(10)
            .to_string()
        )
        print("\nTop vendors:")  # noqa: T201
        print(top_vendors)  # noqa: T201


if __name__ == "__main__":
    # Make seaborn styles consistent
    sns.set_theme(style="whitegrid")
    os.environ.setdefault("MPLBACKEND", "Agg")
    main()

