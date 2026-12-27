
import argparse
from pathlib import Path
import pandas as pd
import numpy as np

CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}

def load_and_clean(path):
    raw = pd.read_csv(path)
    required = {"order_id","customer_id","city","created_at","source_system","status","gmv",
                "discount","delivery_fee","promised_minutes","delivered_minutes","is_test"}
    missing = required - set(raw.columns)
    if missing:
        raise ValueError(f"Missing required columns: {sorted(missing)}")

    # Duplicate rule follows the candidate's stated rule. Preserve first occurrence.
    dedup = raw.drop_duplicates(subset=["order_id", "status"], keep="first").copy()

    # UTC rows are explicitly marked by trailing Z / legacy_pos. App timestamps are naive IST.
    ts_text = dedup["created_at"].astype(str).str.strip()
    is_utc = ts_text.str.endswith("Z") | dedup["source_system"].astype(str).str.lower().eq("legacy_pos")
    parsed = pd.to_datetime(ts_text, errors="coerce", utc=True)
    # For app rows, parse as naive local time and localize to IST.
    app_naive = pd.to_datetime(ts_text.where(~is_utc), errors="coerce")
    app_ist = app_naive.dt.tz_localize("Asia/Kolkata", ambiguous="NaT", nonexistent="NaT")
    utc_ist = parsed.dt.tz_convert("Asia/Kolkata")
    dedup["created_at_ist"] = app_ist
    dedup.loc[is_utc, "created_at_ist"] = utc_ist[is_utc]

    dedup["city_clean"] = (
        dedup["city"].astype(str).str.strip().str.lower().map(CITY_MAP)
    )
    dedup["status_clean"] = dedup["status"].astype(str).str.strip().str.upper()
    dedup["is_test_clean"] = dedup["is_test"].astype(str).str.strip().str.lower().isin(["true","1","yes"])
    dedup["hour_ist"] = dedup["created_at_ist"].dt.hour
    dedup["hour_band"] = np.where(dedup["hour_ist"].between(0,3), "Night (00-04)", "Day (04-24)")
    dedup["is_night"] = dedup["hour_ist"].between(0,3)

    # Refund rows have -R order IDs. Attach refund amount to the base order ID.
    refunds = dedup[dedup["status_clean"].eq("REFUNDED")].copy()
    refunds["base_order_id"] = refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
    refund_by_order = refunds.groupby("base_order_id")["gmv"].sum().rename("refund_gmv")
    delivered = dedup[dedup["status_clean"].eq("DELIVERED")].copy()
    delivered["base_order_id"] = delivered["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
    delivered = delivered.merge(refund_by_order, on="base_order_id", how="left")
    delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0.0)
    delivered = delivered[~delivered["is_test_clean"]].copy()
    delivered = delivered[delivered["created_at_ist"].notna()].copy()
    return raw, dedup, delivered

def summarize(path, output):
    raw, dedup, delivered = load_and_clean(path)
    launch = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")
    since = delivered[delivered["created_at_ist"] >= launch].copy()
    delivered.to_csv(output, index=False)
    audit = {
        "raw_rows": len(raw),
        "rows_after_order_status_dedup": len(dedup),
        "duplicate_order_status_rows_removed": len(raw)-len(dedup),
        "utc_timestamp_rows_by_source_or_Z": int((raw["source_system"].astype(str).str.lower().eq("legacy_pos") | raw["created_at"].astype(str).str.endswith("Z")).sum()),
        "test_rows_after_dedup": int(dedup["is_test_clean"].sum()),
        "refunded_rows_after_dedup": int(dedup["status_clean"].eq("REFUNDED").sum()),
        "cancelled_rows_after_dedup": int(dedup["status_clean"].eq("CANCELLED").sum()),
        "unmapped_city_rows_after_dedup": int(dedup["city_clean"].isna().sum()),
        "delivered_non_test_all_weeks": len(delivered),
        "delivered_non_test_since_launch": len(since),
    }
    print("\nDATA QUALITY / ROW COUNTS")
    for k,v in audit.items(): print(f"{k}: {v}")
    if len(since):
        since["net_gmv"] = since["gmv"] + since["refund_gmv"]
        print("\nORDERS-ONLY METRICS SINCE LAUNCH")
        print("Net GMV by city:")
        print(since.groupby("city_clean")["net_gmv"].sum().sort_values(ascending=False).to_string())
        print("\nNight share (%):", round(100*since["is_night"].mean(), 2))
        print("\nAOV GMV by band:")
        print(since.groupby("hour_band")["gmv"].mean().round(2).to_string())
        print("\nOn-time % by band:")
        ontime = since["delivered_minutes"].le(since["promised_minutes"])
        print((100*ontime.groupby(since["hour_band"]).mean()).round(2).to_string())
        night_counts = since[since["is_night"]].groupby("customer_id").size()
        repeat_rate = 100 * (night_counts >= 2).mean() if len(night_counts) else 0
        print("\nNight repeat rate (% of night customers with 2+ night orders):", round(repeat_rate, 2))
        print("\nRefunded GMV % by band:")
        refund_rate = 100*since.groupby("hour_band")["refund_gmv"].sum().abs()/since.groupby("hour_band")["gmv"].sum()
        print(refund_rate.round(2).to_string())
    print(f"\nCleaned delivered orders written to: {output}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="data/orders.csv")
    ap.add_argument("--output", default="data/cleaned_orders.csv")
    args = ap.parse_args()
    summarize(args.input, args.output)
