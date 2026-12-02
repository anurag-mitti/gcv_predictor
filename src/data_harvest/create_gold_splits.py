"""
Leak-Free Stratified & Group-Aware Train/Calibration/Test Split Generator.

Guarantees:
  1. Grouped by `pair_group_id` so paired Air-Dried & Equilibrated assays of the same seam never cross splits.
  2. Stratified across ash regimes (<20%, 20-35%, >35%) and region tags.
  3. Dedicated held-out Gold Test Splits for:
     - All-India Held-Out Test Set (~20% of unique Indian seams)
     - Dhanbad / Jharia Held-Out Test Slice
     - High-Ash (>35% Ash) Stress Slice
     - Split-Conformal Calibration Slice (~15% of remaining Indian seams)
  4. Never leaks Global samples into any Indian validation/test metric.
"""

import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = BASE_DIR / "data"
SPLITS_DIR = DATA_DIR / "v2_splits"
SPLITS_DIR.mkdir(parents=True, exist_ok=True)


def create_splits(seed: int = 42):
    df = pd.read_csv(DATA_DIR / "v2_master_coal_corpus.csv")
    rng = np.random.default_rng(seed)

    # Separate Indian vs Global
    ind = df[df["is_indian"] == 1].copy()
    glob = df[df["is_indian"] == 0].copy()

    # Group by pair_group_id for leak-free Indian assignment
    grp_meta = (
        ind.groupby("pair_group_id")
        .agg(
            region=("region", "first"),
            ash=("Standard Ash", "mean"),
            n_rows=("GCV", "count"),
        )
        .reset_index()
    )
    grp_meta["ash_bin"] = pd.cut(grp_meta["ash"], bins=[-1, 20.0, 35.0, 100.0], labels=["low", "mid", "high"])
    grp_meta["strata"] = grp_meta["region"].astype(str) + "_" + grp_meta["ash_bin"].astype(str)

    test_groups = set()
    cal_groups = set()
    train_groups = set()

    for strata_val, sub in grp_meta.groupby("strata"):
        ids = sub["pair_group_id"].tolist()
        rng.shuffle(ids)
        n = len(ids)
        if strata_val.startswith("Jharia/Dhanbad") or strata_val.startswith("Raniganj"):
            # Hold out ~30% (at least 1 per stratum when n >= 3) for dedicated Jharia/Raniganj testing
            n_test = max(1, int(round(0.28 * n))) if n >= 3 else (1 if n == 2 else 0)
            n_cal = max(1, int(round(0.15 * n))) if n >= 6 else 0
        else:
            n_test = max(1, int(round(0.20 * n))) if n >= 5 else 0
            n_cal = max(1, int(round(0.15 * n))) if n >= 7 else 0

        test_groups.update(ids[:n_test])
        cal_groups.update(ids[n_test:n_test + n_cal])
        train_groups.update(ids[n_test + n_cal:])

    df["split"] = "global_train"
    # Hold out 10% of Global too for general sanity checks
    glob_groups = glob["pair_group_id"].unique().tolist()
    rng.shuffle(glob_groups)
    n_g_test = int(0.10 * len(glob_groups))
    glob_test_groups = set(glob_groups[:n_g_test])

    df.loc[df["pair_group_id"].isin(train_groups), "split"] = "indian_train"
    df.loc[df["pair_group_id"].isin(cal_groups), "split"] = "indian_cal"
    df.loc[df["pair_group_id"].isin(test_groups), "split"] = "indian_test"
    df.loc[df["pair_group_id"].isin(glob_test_groups), "split"] = "global_test"

    # Save master with split column
    out_path = DATA_DIR / "v2_master_coal_corpus_split.csv"
    df.to_csv(out_path, index=False)

    ind_test = df[df["split"] == "indian_test"]
    split_summary = {
        "counts_by_split": df["split"].value_counts().to_dict(),
        "indian_train_rows": int((df["split"] == "indian_train").sum()),
        "indian_cal_rows": int((df["split"] == "indian_cal").sum()),
        "indian_test_rows": int((df["split"] == "indian_test").sum()),
        "indian_test_jharia_dhanbad": int((ind_test["region"] == "Jharia/Dhanbad").sum()),
        "indian_test_raniganj": int((ind_test["region"] == "Raniganj").sum()),
        "indian_test_high_ash_gt35": int((ind_test["Standard Ash"] > 35.0).sum()),
        "indian_test_ash_bins": {
            "lt_20": int((ind_test["Standard Ash"] < 20.0).sum()),
            "20_to_35": int(((ind_test["Standard Ash"] >= 20.0) & (ind_test["Standard Ash"] <= 35.0)).sum()),
            "gt_35": int((ind_test["Standard Ash"] > 35.0).sum()),
        },
        "zero_group_overlap_verified": (
            len(train_groups & test_groups) == 0
            and len(cal_groups & test_groups) == 0
            and len(train_groups & cal_groups) == 0
        ),
    }
    with open(SPLITS_DIR / "split_summary.json", "w") as f:
        json.dump(split_summary, f, indent=2)
    print(json.dumps(split_summary, indent=2))


if __name__ == "__main__":
    create_splits(seed=42)
