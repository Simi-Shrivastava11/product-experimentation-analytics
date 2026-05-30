import pandas as pd
import numpy as np
from pathlib import Path
import warnings

warnings.filterwarnings("ignore")


def load_raw_data(filepath: str) -> pd.DataFrame:
    filepath = Path(filepath)
    print(f"Loading: {filepath.name}")
    if filepath.suffix == ".xlsx":
        df = pd.read_excel(filepath, dtype={"CustomerID": str})
    elif filepath.suffix == ".csv":
        df = pd.read_csv(filepath, dtype={"CustomerID": str}, encoding="latin-1")
    else:
        raise ValueError(f"Unsupported file type: {filepath.suffix}")
    print(f"  Loaded {len(df):,} rows x {df.shape[1]} columns")
    return df


def clean_raw_transactions(df: pd.DataFrame) -> tuple:
    summary = {}
    summary["01_raw_rows"] = len(df)

    before = len(df)
    df = df[df["CustomerID"].notna()].copy()
    summary["02_after_remove_missing_customer"] = len(df)
    print(f"  Remove missing CustomerID : -{before - len(df):,} rows")

    before = len(df)
    df = df[~df["InvoiceNo"].astype(str).str.startswith("C")].copy()
    summary["03_after_remove_cancelled"] = len(df)
    print(f"  Remove cancelled invoices : -{before - len(df):,} rows")

    before = len(df)
    df = df[df["Quantity"] > 0].copy()
    summary["04_after_remove_invalid_quantity"] = len(df)
    print(f"  Remove Quantity <= 0      : -{before - len(df):,} rows")

    before = len(df)
    df = df[df["UnitPrice"] > 0].copy()
    summary["05_after_remove_invalid_price"] = len(df)
    print(f"  Remove UnitPrice <= 0     : -{before - len(df):,} rows")

    df["revenue"] = df["Quantity"] * df["UnitPrice"]

    df = df.rename(columns={
        "InvoiceNo":   "order_id",
        "StockCode":   "stock_code",
        "Description": "description",
        "Quantity":    "quantity",
        "InvoiceDate": "order_time",
        "UnitPrice":   "unit_price",
        "CustomerID":  "user_id",
        "Country":     "country",
    })

    df["order_time"] = pd.to_datetime(df["order_time"])
    df["user_id"]    = df["user_id"].astype(str).str.strip()

    summary["06_final_clean_rows"] = len(df)

    print(f"\n  Final clean rows   : {len(df):,}")
    print(f"  Unique customers   : {df['user_id'].nunique():,}")
    print(f"  Unique orders      : {df['order_id'].nunique():,}")
    print(f"  Date range         : {df['order_time'].min().date()} to {df['order_time'].max().date()}")

    return df, summary


def build_orders_base(df_clean: pd.DataFrame) -> pd.DataFrame:
    orders = (
        df_clean
        .groupby(["order_id", "user_id", "country"])
        .agg(
            order_time     = ("order_time", "min"),
            revenue        = ("revenue",    "sum"),
            item_count     = ("stock_code", "nunique"),
            total_quantity = ("quantity",   "sum"),
        )
        .reset_index()
    )

    orders["order_time"] = pd.to_datetime(orders["order_time"])
    orders["revenue"]    = orders["revenue"].round(2)

    print(f"  Orders base : {len(orders):,} orders  |  {orders['user_id'].nunique():,} customers")
    return orders


def build_users_base(orders: pd.DataFrame,
                     dataset_end_date: pd.Timestamp = None) -> pd.DataFrame:
    if dataset_end_date is None:
        dataset_end_date = orders["order_time"].max()

    users = (
        orders
        .groupby("user_id")
        .agg(
            first_purchase_date = ("order_time", "min"),
            last_purchase_date  = ("order_time", "max"),
            prior_purchases     = ("order_id",   "nunique"),
            prior_revenue       = ("revenue",    "sum"),
            country             = ("country",    lambda x: x.mode()[0]),
        )
        .reset_index()
    )

    users["recency_days"]   = (dataset_end_date - users["last_purchase_date"]).dt.days
    users["monetary_value"] = users["prior_revenue"].round(2)
    users["prior_revenue"]  = users["prior_revenue"].round(2)

    users["tenure_months"] = (
        (users["last_purchase_date"] - users["first_purchase_date"])
        .dt.days / 30.44
    ).clip(lower=1.0).round(2)

    users["frequency"] = (users["prior_purchases"] / users["tenure_months"]).round(4)

    print(f"  Users base    : {len(users):,} customers")
    print(f"  Revenue range : £{users['prior_revenue'].min():.2f} to £{users['prior_revenue'].max():,.2f}")
    print(f"  Recency range : {users['recency_days'].min()} to {users['recency_days'].max()} days")

    return users


def assign_customer_segments(users: pd.DataFrame) -> pd.DataFrame:
    users = users.copy()

    revenue_80th = users["prior_revenue"].quantile(0.80)

    users["customer_segment"] = "Returning"
    users.loc[users["prior_purchases"] == 1, "customer_segment"] = "New"
    users.loc[users["recency_days"] > 180,   "customer_segment"] = "At Risk"
    users.loc[users["prior_revenue"] >= revenue_80th, "customer_segment"] = "High Value"

    seg_counts = users["customer_segment"].value_counts()
    print("\n  Customer segment distribution:")
    for seg, count in seg_counts.items():
        pct = count / len(users) * 100
        print(f"    {seg:<12} : {count:>5,}  ({pct:.1f}%)")

    return users