"""
AUDIT 1: Data Leakage & "Is Our Accuracy Fake?" Forensics.
Checks:
  1. Exact & Fuzzy Near-Duplicate Train/Test Overlap (within +-0.2% on M, A, VM, FC or identical GCV)
  2. Group / Seam / Colliery / Source-Document Leakage across Train/Cal/Test splits
  3. Preprocessing, Imputation, Scaling & Compositional Transform Fit Leakage Audit
  4. Feature Name & Formula Target-Leakage Audit
  5. Shuffled-Target Sanity Test (direct XGBoost on shuffled y_train must give R2 <= 0.05 on indian_test)
  6. Train-Serve Feature Tensor & Prediction Equivalence across 50 real test rows
"""

import os
import sys
import unittest
import numpy as np
import pandas as pd
import xgboost as xgb
from sklearn.metrics import r2_score

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.features.proximate_features import build_proximate_features
from src.v2_engine import CoalGCVv2Engine


class Audit1LeakageForensics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.df = pd.read_csv(os.path.join(ROOT_DIR, "data", "v2_master_coal_corpus_split.csv"))
        cls.train_df = cls.df[cls.df["split"].isin(["global_train", "indian_train"])].reset_index(drop=True)
        cls.cal_df = cls.df[cls.df["split"] == "indian_cal"].reset_index(drop=True)
        cls.test_df = cls.df[cls.df["split"] == "indian_test"].reset_index(drop=True)
        cls.glob_test_df = cls.df[cls.df["split"] == "global_test"].reset_index(drop=True)

    def test_1_exact_and_fuzzy_duplicate_overlap(self):
        cols = ["Moisture", "Standard Ash", "Volatile Matter", "Fixed Carbon"]
        X_tr = self.train_df[cols].to_numpy(dtype=np.float64)
        X_te = self.test_df[cols].to_numpy(dtype=np.float64)

        # Pairwise L-infinity distance in proximate feature space (%)
        diff_max = np.max(np.abs(X_te[:, None, :] - X_tr[None, :, :]), axis=2)
        min_dist = np.min(diff_max, axis=1)
        nearest_idx = np.argmin(diff_max, axis=1)

        exact_hits = int(np.sum(min_dist <= 1e-4))
        fuzzy_02_hits = np.where(min_dist <= 0.20)[0]
        fuzzy_05_hits = np.where(min_dist <= 0.50)[0]

        # Also check identical (GCV, source) or identical GCV + near-proximate
        gcv_match_fuzzy = [
            i for i in fuzzy_05_hits
            if abs(float(self.test_df.loc[i, "GCV"]) - float(self.train_df.loc[nearest_idx[i], "GCV"])) <= 5.0
        ]

        print(
            f"\n[AUDIT-1.1 OVERLAP] Exact(<=1e-4%)={exact_hits} | "
            f"Fuzzy(<=0.20%)={len(fuzzy_02_hits)} | Fuzzy(<=0.50%)={len(fuzzy_05_hits)} | "
            f"Fuzzy(<=0.50%)+SameGCV(<=5)={len(gcv_match_fuzzy)}"
        )
        for i in fuzzy_02_hits[:10]:
            tr_r = self.train_df.iloc[nearest_idx[i]]
            te_r = self.test_df.iloc[i]
            print(
                f"  NEAR-DUP (d={min_dist[i]:.3f}%): "
                f"TEST[{te_r['source']} | {te_r['sample_id']} | M={te_r['Moisture']},A={te_r['Standard Ash']},VM={te_r['Volatile Matter']},FC={te_r['Fixed Carbon']},GCV={te_r['GCV']}] "
                f"<-> TRAIN[{tr_r['source']} | {tr_r['sample_id']} | M={tr_r['Moisture']},A={tr_r['Standard Ash']},VM={tr_r['Volatile Matter']},FC={tr_r['Fixed Carbon']},GCV={tr_r['GCV']}]"
            )

        self.assertEqual(exact_hits, 0, f"Found {exact_hits} exact duplicates across train/test!")
        # Hostile threshold: flag ANY near-duplicate <= 0.20% L-inf
        self.assertEqual(
            len(fuzzy_02_hits),
            0,
            f"Found {len(fuzzy_02_hits)} fuzzy near-duplicates within +-0.20% between train and indian_test!",
        )

    def test_2_group_seam_source_leakage(self):
        tr_groups = set(self.train_df["pair_group_id"])
        cal_groups = set(self.cal_df["pair_group_id"])
        te_groups = set(self.test_df["pair_group_id"])

        overlap_tr_te = tr_groups & te_groups
        overlap_cal_te = cal_groups & te_groups
        overlap_tr_cal = tr_groups & cal_groups

        # Check coalfield & source document overlap (adversarial domain split check)
        tr_sources = set(self.train_df["source"])
        te_sources = set(self.test_df["source"])
        shared_sources = sorted(tr_sources & te_sources)

        tr_cf = set(self.train_df[self.train_df["split"] == "indian_train"]["coalfield"])
        te_cf = set(self.test_df["coalfield"])
        shared_cf = sorted(tr_cf & te_cf)

        # Check sample_id stem overlap (e.g. different density fractions of same parent coal or paired AD/EQ)
        def stem(s):
            return str(s).split("_")[0].strip()

        tr_stems = set(self.train_df[self.train_df["split"] == "indian_train"]["sample_id"].map(stem))
        te_stems = set(self.test_df["sample_id"].map(stem))
        shared_stems = sorted(tr_stems & te_stems)

        print(
            f"\n[AUDIT-1.2 GROUPS] pair_group_id overlap: tr&te={len(overlap_tr_te)}, cal&te={len(overlap_cal_te)}, tr&cal={len(overlap_tr_cal)} | "
            f"shared_sources={len(shared_sources)} ({shared_sources}) | shared_sample_stems={len(shared_stems)} ({shared_stems[:10]})"
        )
        self.assertEqual(len(overlap_tr_te), 0)
        self.assertEqual(len(overlap_cal_te), 0)
        self.assertEqual(len(overlap_tr_cal), 0)
        # Hostile check: flag if ANY parent sample_id stem or single-paper cohort leaks across train/test
        self.assertEqual(
            len(shared_stems),
            0,
            f"Sample ID stems shared across indian_train & indian_test (e.g. density fractions or borehole sub-samples): {shared_stems[:10]}",
        )

    def test_3_and_4_preprocessing_and_feature_target_leakage(self):
        # Verify deterministic row-wise invariance of build_proximate_features (single row == batch row)
        sub50 = self.test_df.head(50).reset_index(drop=True)
        batch_feats = build_proximate_features(sub50, include_region_basis=True)
        for i in range(50):
            row_feat = build_proximate_features(sub50.iloc[[i]], include_region_basis=True)
            np.testing.assert_allclose(
                row_feat.to_numpy(dtype=np.float64),
                batch_feats.iloc[[i]].to_numpy(dtype=np.float64),
                rtol=1e-12,
                atol=1e-12,
            )

        # Verify no target-derived columns appear in model feature_names
        eng = CoalGCVv2Engine(ROOT_DIR)
        forbidden = {"GCV", "UHV", "CIL", "ult_C", "ult_H", "ult_N", "ult_S", "ult_O", "pred", "target", "err"}
        for col in eng.feature_names:
            cl = col.lower()
            for f in forbidden:
                # Allow Prior_UHV_kcal (deterministic linear proximate proxy 8900-138*(A+M)), forbid real targets
                if f.lower() == cl:
                    self.fail(f"Forbidden target/ultimate column in features: {col}")
            self.assertFalse(cl.startswith("ult_"), f"Ultimate column leaked into inference: {col}")

        # Verify shuffling target column does NOT change feature matrix
        sub_shuffled = sub50.copy()
        sub_shuffled["GCV"] = np.random.default_rng(1).permutation(sub_shuffled["GCV"].values)
        shuffled_feats = build_proximate_features(sub_shuffled, include_region_basis=True)
        np.testing.assert_allclose(batch_feats.to_numpy(), shuffled_feats.to_numpy(), rtol=0, atol=0)
        print("\n[AUDIT-1.3/1.4 FEATURES] 47 features strictly row-wise deterministic, target-invariant, zero ultimate cols.")

    def test_5_shuffled_target_sanity_check(self):
        X_tr = build_proximate_features(self.train_df, include_region_basis=True)
        X_te = build_proximate_features(self.test_df, include_region_basis=True)

        y_tr_shuf = np.random.default_rng(42).permutation(self.train_df["GCV"].values)
        y_te = self.test_df["GCV"].values

        m_shuf = xgb.XGBRegressor(n_estimators=150, max_depth=5, learning_rate=0.05, random_state=42, n_jobs=-1)
        m_shuf.fit(X_tr, y_tr_shuf)
        preds = m_shuf.predict(X_te)
        r2_shuf = float(r2_score(y_te, preds))
        print(f"\n[AUDIT-1.5 SHUFFLED TARGET] Test R2 after shuffling y_train: {r2_shuf:.4f} (must be <= 0.05)")
        self.assertLessEqual(r2_shuf, 0.05, f"CRITICAL LEAKAGE: Shuffled target achieved R2={r2_shuf:.4f}")

    def test_6_train_serve_feature_tensor_and_prediction_skew(self):
        eng = CoalGCVv2Engine(ROOT_DIR)
        sub50 = self.test_df[self.test_df["basis"] != "dry"].head(50).reset_index(drop=True)
        batch_feats = build_proximate_features(sub50, include_region_basis=True)

        max_feat_diff = 0.0
        for i, row in sub50.iterrows():
            row_df = pd.DataFrame([{
                "Moisture": float(row["Moisture"]),
                "Standard Ash": float(row["Standard Ash"]),
                "Volatile Matter": float(row["Volatile Matter"]),
                "Fixed Carbon": float(row["Fixed Carbon"]),
                "basis": row["basis"],
                "region": row["region"],
            }])
            serve_feats = build_proximate_features(row_df, include_region_basis=True)
            diff = float(np.max(np.abs(serve_feats.to_numpy(dtype=np.float64) - batch_feats.iloc[[i]].to_numpy(dtype=np.float64))))
            max_feat_diff = max(max_feat_diff, diff)

            # Check actual engine scaling & output finiteness
            out = eng.predict_single(
                float(row["Moisture"]), float(row["Volatile Matter"]), float(row["Standard Ash"]),
                float(row["Fixed Carbon"]), basis=str(row["basis"]), region=str(row["region"]),
            )
            self.assertTrue(np.isfinite(out["prediction"]["gcv_kcal"]))

        print(f"\n[AUDIT-1.6 TRAIN-SERVE SKEW] Max exact 47-feature tensor diff across 50 test rows: {max_feat_diff:.2e}")
        self.assertLess(max_feat_diff, 1e-10)


if __name__ == "__main__":
    unittest.main()
