"""
AUDIT 4: Uncertainty Calibration & Out-of-Distribution (OOD) Loopholes.
Checks:
  1. Conformal interval empirical coverage (90% & 95%) on All Indian (257), Verified Indian (239),
     Verified High-Ash >35% (95), and Unseen Global (374), plus width sanity (<1500 kcal/kg).
  2. Adversarial OOD attacks: Biomass (high VM), Petcoke (ultra-high FC), High-Ash Shale,
     and impossible lignite/mineral blends. Flags any unflagged OOD attack!
"""

import os
import sys
import unittest
import numpy as np
import pandas as pd

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.v2_engine import CoalGCVv2Engine


class Audit4UncertaintyOOD(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eng = CoalGCVv2Engine(ROOT_DIR)
        cls.df = pd.read_csv(os.path.join(ROOT_DIR, "data", "v2_master_coal_corpus_split.csv"))

    def _eval_conformal(self, name: str, sub: pd.DataFrame):
        cov90, cov95, w95 = [], [], []
        for _, r in sub.iterrows():
            out = self.eng.predict_single(
                float(r["Moisture"]), float(r["Volatile Matter"]), float(r["Standard Ash"]),
                float(r["Fixed Carbon"]), basis=str(r["basis"]), region=str(r["region"]),
            )["prediction"]
            y = float(r["GCV"])
            cov90.append(out["ci90_low"] <= y <= out["ci90_high"])
            cov95.append(out["ci_low"] <= y <= out["ci_high"])
            w95.append(out["ci_high"] - out["ci_low"])
        c90 = float(np.mean(cov90) * 100.0)
        c95 = float(np.mean(cov95) * 100.0)
        med_w = float(np.median(w95))
        print(f"  {name:30s} (N={len(sub):3d}) | Cov90={c90:5.1f}% | Cov95={c95:5.1f}% | Median 95% Width={med_w:6.1f} kcal/kg")
        return c90, c95, med_w

    def test_1_conformal_coverage_across_domains(self):
        ind_all = self.df[self.df["split"] == "indian_test"].reset_index(drop=True)
        ind_ver = ind_all[ind_all["source"] != "SirTNT_Indian_Coal_CSV"].reset_index(drop=True)
        ind_ha = ind_ver[ind_ver["Standard Ash"] > 35.0].reset_index(drop=True)

        df_v0 = pd.read_csv(os.path.join(ROOT_DIR, "data", "processed_coal.csv"))
        v0_keys = set(zip(
            np.round(df_v0["Moisture"], 2), np.round(df_v0["Standard Ash"], 2),
            np.round(df_v0["Volatile Matter"], 2), np.round(df_v0["Fixed Carbon"], 2),
        ))
        glob_raw = self.df[self.df["split"] == "global_test"].reset_index(drop=True)
        glob_unseen = glob_raw[[
            k not in v0_keys for k in zip(
                np.round(glob_raw["Moisture"], 2), np.round(glob_raw["Standard Ash"], 2),
                np.round(glob_raw["Volatile Matter"], 2), np.round(glob_raw["Fixed Carbon"], 2),
            )
        ]].reset_index(drop=True)

        print("\n[AUDIT-4.1 CONFORMAL COVERAGE]")
        _, c95_ver, w_ver = self._eval_conformal("Verified Indian Test", ind_ver)
        _, c95_ha, w_ha = self._eval_conformal("Verified High-Ash (>35%)", ind_ha)
        _, c95_all, w_all = self._eval_conformal("Unfiltered All Indian Test", ind_all)
        _, c95_glob, w_glob = self._eval_conformal("Unseen Global Test", glob_unseen)

        self.assertGreaterEqual(c95_ver, 92.0)
        self.assertLessEqual(w_ver, 1500.0)
        # Strict check: Global Test & High-Ash must not drop sharply below nominal 95% (flagging calibration domain gap)
        self.assertGreaterEqual(c95_ha, 90.0, f"High-Ash coverage {c95_ha:.1f}% < 90%!")
        self.assertGreaterEqual(c95_glob, 90.0, f"Unseen Global conformal coverage dropped to {c95_glob:.1f}% (< 90%)!")

    def test_2_ood_attack_vectors(self):
        attacks = [
            ("Woody Biomass (VM=64%, A=3%)", 8.0, 64.0, 3.0, 25.0),
            ("Petcoke (FC=90%, VM=8%, A=1%)", 1.0, 8.0, 1.0, 90.0),
            ("Carbonaceous Shale (A=69%)", 1.5, 11.5, 69.0, 18.0),
            ("Impossible Wet Rock (M=42%, A=52%)", 42.0, 4.0, 52.0, 2.0),
            ("Pure Graphite (FC=96%, M=1%, VM=1%)", 1.0, 1.0, 2.0, 96.0),
        ]
        print("\n[AUDIT-4.2 OOD ATTACK VECTORS]")
        missed = []
        for label, m, vm, a, fc in attacks:
            res = self.eng.predict_single(m, vm, a, fixed_carbon=fc, basis="air_dried", region="Unknown")
            ood = res["ood"]
            print(f"  {label:38s} -> Pred={res['prediction']['gcv_kcal']:6.1f} | D_M={ood['mahalanobis_dist']:5.2f} | iso={ood['iso_forest_anomaly']} | anomalous={ood['is_anomalous']} | status={ood['status']}")
            if not ood["is_anomalous"]:
                missed.append((label, ood["mahalanobis_dist"], ood["status"]))

        self.assertEqual(len(missed), 0, f"OOD Detector FAILED to flag non-coal attacks as anomalous: {missed}")


if __name__ == "__main__":
    unittest.main()
