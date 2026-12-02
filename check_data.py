"""Inspect hotels.csv before exploratory plotting or hypothesis tests."""
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data"/"hotels.csv"
MONTHS=["January","February","March","April","May","June","July","August","September","October","November","December"]

def cancellation_summary(frame,label):
    """Print overall and per-hotel cancellation counts and conditional rates."""
    canceled=int(frame["is_canceled"].eq(1).sum()); n=len(frame)
    print(f"{label}: cancellations={canceled:,}; bookings n={n:,}; rate={canceled/n:.4%}")
    by_hotel=frame.groupby("hotel",observed=True)["is_canceled"].agg(["sum","count","mean"])
    for hotel,row in by_hotel.iterrows():
        print(f"  {hotel}: cancellations={int(row['sum']):,}; n={int(row['count']):,}; rate={row['mean']:.4%}")

def main():
    """Print schema, missingness, duplicate sensitivity, and date coverage."""
    df=pd.read_csv(DATA)
    print("shape:",df.shape)
    print("dtypes:\n",df.dtypes.to_string())
    print("missing values per column:\n",df.isna().sum().to_string())
    duplicates=int(df.duplicated().sum())
    print(f"exact duplicate rows: {duplicates:,} ({duplicates/len(df):.3%} of rows)")
    print("Data-quality decision: no booking ID exists, so exact-equal rows cannot be confirmed as duplicate bookings. Keep all rows as primary; report exact-dedup sensitivity.")
    print("Leakage excluded: reservation_status is the outcome recorded as text; reservation_status_date is assigned when that outcome is set.")
    month_index={month:index for index,month in enumerate(MONTHS)}
    dates=df[["arrival_date_year","arrival_date_month"]].drop_duplicates().copy()
    dates["month_index"]=dates.arrival_date_month.map(month_index)
    dates=dates.sort_values(["arrival_date_year","month_index"])
    first,last=dates.iloc[0],dates.iloc[-1]
    print(f"arrival coverage: {first.arrival_date_month} {int(first.arrival_date_year)} to {last.arrival_date_month} {int(last.arrival_date_year)}")
    cancellation_summary(df,"With all source rows")
    cancellation_summary(df.drop_duplicates(),"After exact-row deduplication (sensitivity only)")
    print("placeholder review: children missing -> leave missing and report n; company/agent missing -> not recorded/not applicable; meal 'Undefined' is an explicit no-meal category, not a null; reservation_status fields are excluded from predictors.")

if __name__=="__main__": main()
