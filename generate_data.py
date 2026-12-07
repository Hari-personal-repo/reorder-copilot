# %% imports

import pandas as pd
import numpy as np
from pathlib import Path


# %% Parameters

WEEKDAY_FACTORS = np.array([0.9, 0.9, 0.95, 1.0, 1.1, 1.2, 0.95])


# %% SKU Master

def make_sku_master(rng, n=40):
    df = pd.DataFrame({
        "sku_id": [f"SKU{i:03d}" for i in range(1, n+1)],
        "sku_name": [f"Product {i:03d}" for i in range(1, n+1)],
        "category": rng.choice(["Beverage", "Snacks", "Dairy", "Household"], size=n),
        "unit_cost": rng.uniform(30, 300, size=n).round(2),
        "case_pack_size": rng.choice([6, 12, 24, 48], size=n),
        "unit_weight_kg": rng.uniform(0.5, 4.5, size=n).round(2),
        "lead_time_days": rng.integers(3, 11, size=n),
        "base_daily_demand": rng.uniform(5, 40, size=n).round(1),
    })

    df["moq_units"] = df["case_pack_size"] * rng.integers(1, 5, size=n)
    df["safety_stock_units"] = (df["base_daily_demand"] * rng.integers(2, 5, size=n)).round().astype(int)
    df["shortage_penalty"] = (df["unit_cost"] * rng.uniform(0.2, 0.5, size=n)).round(2)
    return df




# %% Daily Sales
def make_sales_daily(rng, sku_master, days=180, end_date="2026-11-30"):
    dates = pd.date_range(end=end_date, periods=days, freq="D")
    sku_dt_pair = pd.MultiIndex.from_product([sku_master["sku_id"], dates], names=["sku_id", "sales_date"]).to_frame(index=False)
    df_merged = sku_dt_pair.merge(sku_master[["sku_id", "base_daily_demand"]], on="sku_id")
    multiplier = WEEKDAY_FACTORS[df_merged["sales_date"].dt.day_of_week]
    df_merged["expected"] = df_merged["base_daily_demand"] * multiplier
    df_merged["units_sold"] = rng.poisson(lam=df_merged["expected"])
    df = df_merged[["sku_id", "sales_date", "units_sold"]]
    return df




# %% Inventory Snapshot
def make_inventory_snapshot(rng, sku_master, sales_daily):
    n = len(sku_master["sku_id"])
    snapshot_date = sales_daily["sales_date"].max() + pd.Timedelta(days=1)
    positions = rng.choice(n, size=10, replace=False)
    hand_mask = np.zeros(n, dtype=bool)
    hand_mask[positions] = True
    df = pd.DataFrame({
        "sku_id": sku_master["sku_id"],
        "snapshot_date": snapshot_date,
        "on_hand_units": (sku_master["base_daily_demand"] * np.where(hand_mask, rng.uniform(3, 15, size=n), rng.uniform(25, 45, size=n))).round().astype(int),
        "on_order_units": sku_master["case_pack_size"] * np.where(rng.random(n)<0.2, rng.integers(1, 5, size=n), 0)
    })
    return df


# %% Validate function
def validate(sku_master, sales_daily, inventory_snapshot):
    assert sku_master.shape[0] == 40, "sku_master should have 40 rows"
    assert sales_daily.shape[0] == 7200, "sales_daily should have 7200 rows"
    assert inventory_snapshot.shape[0] == 40, "inventory_snapshot should have 40 rows"
    assert (sales_daily["units_sold"] >= 0).all() == True, "Number of units sold should be non-negative" 
    assert sales_daily.isna().sum().sum() == 0, "No nulls in sales"
    assert sku_master.duplicated(["sku_id"]).any() == False, "sku_ids must be unique"
    assert sales_daily.duplicated(["sku_id", "sales_date"]).any() == False, "sales_daily indexes must be unique"
    assert (sku_master["moq_units"] % sku_master["case_pack_size"]).eq(0).all() == True, "Modulus of moq_units and case_pack_size should be 0"

    need = (sku_master["base_daily_demand"] * (sku_master["lead_time_days"] + 7)
        + sku_master["safety_stock_units"]
        - inventory_snapshot["on_hand_units"] - inventory_snapshot["on_order_units"]).clip(lower=0)

    assert (need > 0).sum() in (8,9,10,11,12), "8-12 SKUs, shoudld be in the need of ordering "

    cover = inventory_snapshot["on_hand_units"] / sku_master["base_daily_demand"]
    
    assert (cover < sku_master["lead_time_days"] + 14).sum() in (8,9,10,11,12), "8-12 SKUs should not be covered with on-hand inventory"

# %% main

def main(): 
    rng = np.random.default_rng(42)
    sku_master = make_sku_master(rng, n=40)
    sales_daily = make_sales_daily(rng, sku_master)
    inventory_snapshot = make_inventory_snapshot(rng, sku_master, sales_daily)
    validate(sku_master, sales_daily, inventory_snapshot)
    out_dir = Path(__file__).parent / "data"
    out_dir.mkdir(exist_ok=True)
    sku_master.drop(columns=["base_daily_demand"]).to_csv(out_dir/"sku_master.csv", index=False, lineterminator="\n")
    sales_daily.to_csv(out_dir/"sales_daily.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")
    inventory_snapshot.to_csv(out_dir/"inventory_snapshot.csv", index=False, date_format="%Y-%m-%d", lineterminator="\n")


# %% Entry point

if __name__ == "__main__":
    main()




# ========================================================================================================
# # %% Overall checks
# need = (sku_master["base_daily_demand"] * (sku_master["lead_time_days"] + 7)
#         + sku_master["safety_stock_units"]
#         - inv["on_hand_units"] - inv["on_order_units"]).clip(lower=0)
# (need * sku_master["unit_cost"]).sum(), (need * sku_master["unit_weight_kg"]).sum()


# # %% checks-2
# (need > 0).sum()                                    # about 10 to 12 SKUs


# # %% checks-3
# cover = inv["on_hand_units"] / sku_master["base_daily_demand"]
# (cover < sku_master["lead_time_days"] + 14).sum()   # about 10


# # %% Check make_inventory_snapshot

# # inv = make_inventory_snapshot(rng, sku_master, sales_daily)
# # inv.shape                                   # (40, 4)
# # inv.dtypes                                  # on_hand_units and on_order_units are int64
# # inv["snapshot_date"].unique()               # one date: 2026-12-01
# # inv["on_order_units"].gt(0).sum()           # about 8, random
# # (inv["on_order_units"] % sku_master["case_pack_size"]).eq(0).all()   # True

# # cover = inv["on_hand_units"] / sku_master["base_daily_demand"]
# # (cover < sku_master["lead_time_days"] + 14).sum()   # about 10


# # %% Check make_sales_daily

# # sales_daily.shape                                    # (7200, 3)
# # sales_daily.isna().sum()                             # all zeros
# # sales_daily["units_sold"].min()                      # 0 or more
# # sales_daily.dtypes                                   # units_sold is int64, sales_date is datetime64
# # sales_daily.duplicated(["sku_id", "sales_date"]).any()   # False

# # # is the data centered on the plan?
# # sales_daily["units_sold"].mean(), sku_master["base_daily_demand"].mean()   # close to each other

# # # does the weekly shape show up?
# # sales_daily.groupby(sales_daily["sales_date"].dt.dayofweek)["units_sold"].mean()


# # %% Check make_sku_master

# # df.shape                                  # (40, 11): 10 final columns plus the helper
# # df["sku_id"].is_unique                    # True
# # (df["moq_units"] % df["case_pack_size"]).eq(0).all()   # True
# # (df["safety_stock_units"] / df["base_daily_demand"]).describe()   # min near 2, max near 4
# # df.dtypes


# # %% testing

# # dt = pd.date_range(end="2026-11-30", periods=10, freq="D")
# # dt.max()+dt.freq
# # new_frame = pd.MultiIndex.from_product([df["sku_id"], dt], names=["a", "b"]).to_frame(index=False)
# # new_frame.shape

# # print(dt[-1])

# # rng.integers(1, 11)

# # rng.choice(['a', 'b', 'c'], size=10)

# # n = 20
# # positions = rng.choice(n, size=10, replace=False)
# # print(positions)
# # x=np.zeros(n, dtype=bool)
# # x[positions]= True
# # print(x)
# # for i in range(10, n+1):
# #     print(f"{i:03d}")

# # rng.random(10)

# # order_mask = np.zeros(n, dtype=bool)
# # print(rng.random(n)<0.2)
# # arr = np.random(n)<0.2
# # print(arr)
# # np.where((rng.random(n)<0.2), rng.integers(1, 4, size=n), 0)
# # n=10
# # print(rng.choice(n, size=10, replace=False))

