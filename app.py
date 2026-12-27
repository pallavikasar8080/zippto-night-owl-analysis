import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="Zippto Night Owl", page_icon="🦉", layout="wide")
st.title("Zippto Night Owl — Late-night order analytics")
st.caption("Dashboard based on the supplied orders.csv. Cost-based margin and experiment panels require supporting source files.")

@st.cache_data
def load_data():
    p = Path("data/cleaned_orders.csv")
    if p.exists():
        df = pd.read_csv(p, parse_dates=["created_at_ist"])
    else:
        p = Path("data/orders.csv")
        if not p.exists():
            return None
        raw = pd.read_csv(p)
        # Keep dashboard resilient; full cleaning is performed by src/analysis.py.
        raw = raw.drop_duplicates(["order_id", "status"], keep="first")
        ts = raw["created_at"].astype(str).str.strip()
        utc = ts.str.endswith("Z") | raw["source_system"].astype(str).str.lower().eq("legacy_pos")
        parsed_utc = pd.to_datetime(ts, errors="coerce", utc=True).dt.tz_convert("Asia/Kolkata")
        parsed_app = pd.to_datetime(ts.where(~utc), errors="coerce").dt.tz_localize("Asia/Kolkata")
        raw["created_at_ist"] = parsed_app
        raw.loc[utc, "created_at_ist"] = parsed_utc[utc]
        city_map = {
            "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
            "mumbai": "Mumbai", "bombay": "Mumbai",
            "gurugram": "Gurugram", "gurgaon": "Gurugram",
            "hyderabad": "Hyderabad", "hyd": "Hyderabad"
        }
        raw["city_clean"] = raw["city"].astype(str).str.strip().str.lower().map(city_map)
        raw["status_clean"] = raw["status"].astype(str).str.upper().str.strip()
        raw["is_test_clean"] = raw["is_test"].astype(str).str.lower().isin(["true", "1", "yes"])
        df = raw[(raw["status_clean"] == "DELIVERED") & (~raw["is_test_clean"])].copy()

    # Ensure timezone-aware created_at_ist
    df["created_at_ist"] = pd.to_datetime(df["created_at_ist"], errors="coerce")
    if df["created_at_ist"].dt.tz is None:
        df["created_at_ist"] = df["created_at_ist"].dt.tz_localize("Asia/Kolkata")
    else:
        df["created_at_ist"] = df["created_at_ist"].dt.tz_convert("Asia/Kolkata")

    # Always ensure derived columns exist (fixes KeyError on cleaned_orders.csv)
    if "hour_ist" not in df.columns:
        df["hour_ist"] = df["created_at_ist"].dt.hour
    if "hour_band" not in df.columns:
        df["hour_band"] = np.where(df["hour_ist"].between(0, 3), "Night (00-04)", "Day (04-24)")
    if "on_time" not in df.columns:
        valid = df["delivered_minutes"].notna() & df["promised_minutes"].notna()
        df["on_time"] = np.where(
            valid,
            df["delivered_minutes"] <= df["promised_minutes"],
            np.nan
        )

    return df

df = load_data()
if df is None:
    st.error("Place orders.csv in the data folder.")
    st.stop()

launch = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")
df = df[df["created_at_ist"] >= launch].copy()

cities = sorted(df["city_clean"].dropna().unique())
city_choice = st.sidebar.multiselect("City", cities, default=cities)
bands = sorted(df["hour_band"].dropna().unique())
band_choice = st.sidebar.multiselect("Hour band", bands, default=bands)

df = df[df["city_clean"].isin(city_choice) & df["hour_band"].isin(band_choice)].copy()
if df.empty:
    st.warning("No rows match the selected filters.")
    st.stop()

# Ensure numeric types for calculations
df["on_time"] = pd.to_numeric(df["on_time"], errors="coerce")

orders = len(df)
gmv = df["gmv"].sum()
aov = df["gmv"].mean()
on_time_valid = df["on_time"].dropna()
on_time = float(on_time_valid.mean() * 100) if len(on_time_valid) > 0 else 0.0

c1, c2, c3, c4 = st.columns(4)
c1.metric("Delivered orders", f"{orders:,}")
c2.metric("GMV", f"₹{gmv:,.0f}")
c3.metric("Average order value", f"₹{aov:,.2f}")
c4.metric("On-time delivery", f"{on_time:.1f}%")

st.subheader("Performance by hour band")
band = df.groupby("hour_band", dropna=False).agg(
    Orders=("order_id", "count"),
    GMV=("gmv", "sum"),
    AOV=("gmv", "mean"),
    On_time_pct=("on_time", "mean")
).reset_index()
band["On_time_pct"] = band["On_time_pct"] * 100

left, right = st.columns(2)
left.plotly_chart(px.bar(band, x="hour_band", y="Orders", title="Delivered orders by band"), use_container_width=True)
right.plotly_chart(px.bar(band, x="hour_band", y="GMV", title="GMV by band"), use_container_width=True)

st.subheader("City comparison")
city = df.groupby("city_clean").agg(
    Orders=("order_id", "count"),
    GMV=("gmv", "sum"),
    AOV=("gmv", "mean")
).reset_index()
st.plotly_chart(px.bar(city, x="city_clean", y="GMV", color="city_clean", title="GMV by city"), use_container_width=True)

st.subheader("Weekly trend")
df["week"] = df["created_at_ist"].dt.strftime("%Y-%U")
weekly = df.groupby(["week", "hour_band"]).agg(
    Orders=("order_id", "count"),
    GMV=("gmv", "sum")
).reset_index()
st.plotly_chart(px.line(weekly, x="week", y="Orders", color="hour_band", markers=True, title="Weekly delivered orders"), use_container_width=True)

st.subheader("Data table")
display_cols = [
    "order_id", "customer_id", "city_clean", "created_at_ist", "hour_band",
    "gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes", "on_time"
]
st.dataframe(df[[c for c in display_cols if c in df.columns]].head(1000), use_container_width=True)

st.info("Contribution margin is intentionally not displayed: the cost sheet and store-night schedule were not included in the files available for this build. Experiment metrics also require assignment-level data.")
