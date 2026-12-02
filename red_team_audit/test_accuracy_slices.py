"""
AUDIT 3: Brutal Slice-by-Slice Accuracy & Real-World Sanity Check.
Evaluates Render(v0) vs coal-v2 vs Majumder(2008) vs CFRI Statutory across every
Region, Ash bin, Moisture bin, CIL Grade boundary, and Canonical Indian coal.
"""

import os
import sys
import unittest
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, mean_absolute_error, mean_absolute_percentage_error, root_mean_squared_error

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.features.proximate_features import build_proximate_features, compute_cil_grade
from src.v2_engine import CoalGCVv2Engine

GRADE_ORDER = [f"G{i}" for i in range(1, 18)] + ["Below G17"]


def grade_idx(g: str) -> int:
    return GRADE_ORDER.index(g)


class Audit3AccuracySlices(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eng = CoalGCVv2Engine(ROOT_DIR)
        cls.df_split = pd.read_csv(os.path.join(ROOT_DIR, "data", "v2_master_coal_corpus_split.csv"))

        # Load both Indian Test (N=257) and Global Test excluding v0 overlap (N=374)
        cls.ind = cls.df_split[cls.df_split["split"] == "indian_test"].reset_index(drop=True)
        df_v0 = pd.read_csv(os.path.join(ROOT_DIR, "data", "processed_coal.csv"))
        v0_keys = set(zip(
            np.round(df_v0["Moisture"], 2), np.round(df_v0["Standard Ash"], 2),
            np.round(df_v0["Volatile Matter"], 2), np.round(df_v0["Fixed Carbon"], 2),
        ))
        glob_raw = cls.df_split[cls.df_split["split"] == "global_test"].reset_index(drop=True)
        cls.glob = glob_raw[[
            k not in v0_keys for k in zip(
                np.round(glob_raw["Moisture"], 2), np.round(glob_raw["Standard Ash"], 2),
                np.round(glob_raw["Volatile Matter"], 2), np.round(glob_raw["Fixed Carbon"], 2),
            )
        ]].reset_index(drop=True)

        def eval_frame(frame):
            preds = []
            for _, r in frame.iterrows():
                preds.append(cls.eng.predict_single(
                    float(r["Moisture"]), float(r["Volatile Matter"]), float(r["Standard Ash"]),
                    float(r["Fixed Carbon"]), basis=str(r["basis"]), region=str(r["region"]),
                )["prediction"]["gcv_kcal"])
            feats = build_proximate_features(frame, include_region_basis=True)
            out = frame.copy()
            out["pred_v2"] = preds
            out["majumder"] = feats["Prior_Majumder_kcal"].values
            out["cfri"] = feats["Prior_CFRI_Regime"].values
            return out

        cls.ind_eval = eval_frame(cls.ind)
        cls.glob_eval = eval_frame(cls.glob)
        cls.ind_ver = cls.ind_eval[cls.ind_eval["source"] != "SirTNT_Indian_Coal_CSV"].reset_index(drop=True)

    def _slice_report(self, label: str, sub: pd.DataFrame):
        if len(sub) == 0:
            return None
        y = sub["GCV"].values
        p = sub["pred_v2"].values
        m_maj = sub["majumder"].values
        m_cfri = sub["cfri"].values
        rmse = float(root_mean_squared_error(y, p))
        mae = float(mean_absolute_error(y, p))
        mape = float(mean_absolute_percentage_error(y, p) * 100.0)
        max_e = float(np.max(np.abs(p - y)))
        bias = float(np.mean(p - y))
        r_maj = float(root_mean_squared_error(y, m_maj))
        r_cfri = float(root_mean_squared_error(y, m_cfri))
        beat = rmse <= min(r_maj, r_cfri)
        print(
            f"  {label:30s} (N={len(sub):3d}) | RMSE={rmse:6.2f} | MAE={mae:6.2f} | "
            f"MAPE={mape:5.2f}% | MaxE={max_e:7.1f} | Bias={bias:+7.1f} | "
            f"Majumder={r_maj:6.2f} | CFRI={r_cfri:6.2f} | BeatEmp={beat}"
        )
        return {"rmse": rmse, "r_maj": r_maj, "r_cfri": r_cfri, "beat": beat, "n": len(sub)}

    def test_1_stratified_slices_and_empirical_cross_check(self):
        losses = []
        print("\n[AUDIT-3.1 VERIFIED INDIAN TEST SLICES (N=239)]")
        slices_ind = [
            ("All Verified India", self.ind_ver),
            ("Region: Jharia/Dhanbad", self.ind_ver[self.ind_ver["region"] == "Jharia/Dhanbad"]),
            ("Region: Other_India", self.ind_ver[self.ind_ver["region"] == "Other_India"]),
            ("Ash < 15%", self.ind_ver[self.ind_ver["Standard Ash"] < 15.0]),
            ("Ash 15-30%", self.ind_ver[(self.ind_ver["Standard Ash"] >= 15.0) & (self.ind_ver["Standard Ash"] <= 30.0)]),
            ("Ash 30-45%", self.ind_ver[(self.ind_ver["Standard Ash"] > 30.0) & (self.ind_ver["Standard Ash"] <= 45.0)]),
            ("Ash > 45% (Washery Reject)", self.ind_ver[self.ind_ver["Standard Ash"] > 45.0]),
            ("Moisture < 3%", self.ind_ver[self.ind_ver["Moisture"] < 3.0]),
            ("Moisture 3-10%", self.ind_ver[(self.ind_ver["Moisture"] >= 3.0) & (self.ind_ver["Moisture"] <= 10.0)]),
            ("Moisture > 10%", self.ind_ver[self.ind_ver["Moisture"] > 10.0]),
        ]
        for lbl, sub in slices_ind:
            res = self._slice_report(lbl, sub)
            if res and res["n"] >= 3 and not res["beat"]:
                losses.append((lbl, res))

        print("\n[AUDIT-3.1 UNFILTERED ALL INDIAN TEST (N=257) & UNSEEN GLOBAL (N=374)]")
        for lbl, sub in [
            ("Unfiltered All India (257)", self.ind_eval),
            ("Region: Raniganj Unfilt (6)", self.ind_eval[self.ind_eval["region"] == "Raniganj"]),
            ("Unseen Global All (374)", self.glob_eval),
            ("Global Ash < 15%", self.glob_eval[self.glob_eval["Standard Ash"] < 15.0]),
            ("Global Ash 15-30%", self.glob_eval[(self.glob_eval["Standard Ash"] >= 15.0) & (self.glob_eval["Standard Ash"] <= 30.0)]),
            ("Global Ash > 30%", self.glob_eval[self.glob_eval["Standard Ash"] > 30.0]),
        ]:
            res = self._slice_report(lbl, sub)
            if res and res["n"] >= 3 and not res["beat"]:
                losses.append((lbl, res))

        print(f"\n  Slices where coal-v2 LOST to Majumder/CFRI: {[x[0] for x in losses]}")
        self.assertEqual(len(losses), 0, f"coal-v2 lost to 1-line empirical formula on slices: {losses}")

    def test_2_cil_grade_boundary_audit(self):
        for name, sub in [("Verified India (N=239)", self.ind_ver), ("Jharia/Dhanbad (N=10)", self.ind_ver[self.ind_ver["region"] == "Jharia/Dhanbad"])]:
            gt = [grade_idx(compute_cil_grade(v)[0]) for v in sub["GCV"].values]
            gp = [grade_idx(compute_cil_grade(v)[0]) for v in sub["pred_v2"].values]
            diffs = np.array(gp) - np.array(gt)  # negative index = higher band (e.g. G2 < G3) -> OVER-GRADED!
            exact = float(np.mean(diffs == 0) * 100.0)
            off1 = float(np.mean(np.abs(diffs) == 1) * 100.0)
            off2p = float(np.mean(np.abs(diffs) >= 2) * 100.0)
            over_graded = float(np.mean(diffs < 0) * 100.0)
            under_graded = float(np.mean(diffs > 0) * 100.0)
            print(
                f"\n[AUDIT-3.2 CIL GRADE: {name}] Exact={exact:.1f}% | Off-by-1={off1:.1f}% | Off-by-2+={off2p:.1f}% | "
                f"Over-graded={over_graded:.1f}% | Under-graded={under_graded:.1f}%"
            )
            self.assertLessEqual(off2p, 10.0, f"Off-by-2+ grade error rate too high ({off2p:.1f}%) on {name}")

    def test_3_canonical_indian_coals_spot_check(self):
        cases = [
            ("Jharia Prime Coking", 1.8, 22.5, 19.5, "equilibrated", "Jharia/Dhanbad", (5900, 6800)),
            ("Dhanbad G5-G8 Non-Coking", 3.5, 24.0, 26.0, "equilibrated", "Jharia/Dhanbad", (5000, 6000)),
            ("High-Ash >42% Thermal", 6.0, 21.5, 44.0, "equilibrated", "Other_India", (3100, 3950)),
            ("Neyveli Lignite (AR M=42%)", 42.0, 28.0, 8.0, "as_received", "Other_India", (2400, 3600)),
        ]
        print("\n[AUDIT-3.3 CANONICAL SPOT CHECK]")
        for label, m, vm, ash, bas, reg, (lo, hi) in cases:
            r = self.eng.predict_single(m, vm, ash, basis=bas, region=reg)
            gcv = r["prediction"]["gcv_kcal"]
            print(f"  {label:28s}: {gcv:7.1f} kcal/kg (expected {lo}-{hi}) | Grade={r['prediction']['cil_grade']} | OOD={r['ood']['is_anomalous']} (D_M={r['ood']['mahalanobis_dist']})")
            self.assertGreaterEqual(gcv, lo, f"{label} predicted {gcv} < {lo}")
            self.assertLessEqual(gcv, hi, f"{label} predicted {gcv} > {hi}")


if __name__ == "__main__":
    unittest.main()
