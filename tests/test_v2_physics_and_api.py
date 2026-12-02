"""
Complete Phase 1-6 Verification Suite:
  - Basis Conversion & Mass Balance Closure
  - 47-Feature Proximate Engineering & Physics Priors
  - CoalGCVv2Engine End-to-End Inference, Realism, Latency & TreeSHAP Reconciliation
  - 100-Sample Empirical Strict Monotonicity (Ash +5% & Moisture +5% replacing FC)
  - FastAPI /api/health and /api/predict Backward Compatibility & Input Validation
"""

import os
import sys
import unittest
import numpy as np
import pandas as pd

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.data_harvest.basis_converter import (
    KCAL_PER_MJ,
    convert_gcv_to_kcal,
    normalize_basis_label,
    convert_proximate_basis,
    validate_and_reconcile_proximate,
)
from src.features.proximate_features import (
    normalize_region_tag,
    compute_cil_grade,
    build_proximate_features,
    get_monotonic_constraints,
)
from src.v2_engine import CoalGCVv2Engine


class TestBasisAndMassBalance(unittest.TestCase):
    def test_gcv_unit_conversions(self):
        mj = 20.0
        kcal = convert_gcv_to_kcal(mj, "MJ/kg")
        self.assertAlmostEqual(kcal, 20.0 * KCAL_PER_MJ, places=6)
        self.assertAlmostEqual(convert_gcv_to_kcal(kcal, "kcal/kg"), kcal, places=6)
        self.assertAlmostEqual(convert_gcv_to_kcal(20000.0, "kJ/kg"), kcal, places=4)

    def test_basis_label_normalization(self):
        self.assertEqual(normalize_basis_label("Equilibrated (40°C/60% RH)"), "equilibrated")
        self.assertEqual(normalize_basis_label("ADB"), "air_dried")
        self.assertEqual(normalize_basis_label("as-determined"), "air_dried")
        self.assertEqual(normalize_basis_label("As Received (ARB)"), "as_received")
        self.assertEqual(normalize_basis_label("db"), "dry")
        self.assertEqual(normalize_basis_label(None), "air_dried")

    def test_astm_basis_round_trip(self):
        dry = convert_proximate_basis(2.2, 24.5, 22.1, 51.2, 5950.0, "equilibrated", "dry")
        self.assertAlmostEqual(dry["moisture"], 0.0, places=4)
        self.assertAlmostEqual(dry["ash"] + dry["vm"] + dry["fc"], 100.0, places=3)
        back = convert_proximate_basis(
            dry["moisture"], dry["ash"], dry["vm"], dry["fc"], dry["gcv_kcal"],
            "dry", "equilibrated", target_moisture=2.2,
        )
        self.assertAlmostEqual(back["moisture"], 2.2, places=3)
        self.assertAlmostEqual(back["ash"], 24.5, places=2)
        self.assertAlmostEqual(back["vm"], 22.1, places=2)
        self.assertAlmostEqual(back["fc"], 51.2, places=2)
        self.assertAlmostEqual(back["gcv_kcal"], 5950.0, places=0)

    def test_mass_balance_reconciliation(self):
        ok, fc, reason = validate_and_reconcile_proximate(4.5, 35.0, 23.0, None)
        self.assertTrue(ok)
        self.assertAlmostEqual(fc, 37.5, places=4)
        self.assertEqual(reason, "fc_computed_from_difference")

        bad, fc_bad, reason_bad = validate_and_reconcile_proximate(5.0, 35.0, 25.0, 50.0)
        self.assertFalse(bad)
        self.assertIsNone(fc_bad)
        self.assertIn("mass_balance_violation", reason_bad)


class TestProximateFeaturesAndPhysics(unittest.TestCase):
    def test_region_tag_hierarchy(self):
        self.assertEqual(normalize_region_tag("Jharia Coalfield, Dhanbad"), "Jharia/Dhanbad")
        self.assertEqual(normalize_region_tag("BCCL Barakar Seam"), "Jharia/Dhanbad")
        self.assertEqual(normalize_region_tag("Raniganj ECL"), "Raniganj")
        self.assertEqual(normalize_region_tag("Talcher Coalfield, Odisha"), "Other_India")
        self.assertEqual(normalize_region_tag("Powder River Basin, USA"), "Global")
        self.assertEqual(normalize_region_tag(""), "Unknown")

    def test_cil_grade_cutoffs(self):
        self.assertEqual(compute_cil_grade(7150.0)[0], "G1")
        self.assertEqual(compute_cil_grade(5350.0)[0], "G7")
        self.assertEqual(compute_cil_grade(4150.0)[0], "G11")
        self.assertEqual(compute_cil_grade(2350.0)[0], "G17")
        self.assertEqual(compute_cil_grade(1950.0)[0], "Below G17")

    def test_feature_shape_no_nan_and_constraints(self):
        sample = pd.DataFrame([
            {"Moisture": 2.0, "Standard Ash": 22.0, "Volatile Matter": 23.0, "Fixed Carbon": 53.0, "basis": "equilibrated", "region": "Jharia/Dhanbad"},
            {"Moisture": 6.5, "Standard Ash": 42.0, "Volatile Matter": 21.0, "Fixed Carbon": np.nan, "basis": "air_dried", "region": "Talcher"},
        ])
        feats = build_proximate_features(sample, include_region_basis=True)
        self.assertEqual(feats.shape, (2, 47))
        self.assertFalse(feats.isna().any().any())
        self.assertTrue(np.isfinite(feats.to_numpy()).all())
        self.assertAlmostEqual(feats.loc[1, "Fixed Carbon"], 30.5, places=4)

        constraints = get_monotonic_constraints(list(feats.columns))
        self.assertEqual(len(constraints), 47)
        idx = {c: i for i, c in enumerate(feats.columns)}
        self.assertEqual(constraints[idx["Moisture"]], -1)
        self.assertEqual(constraints[idx["Standard Ash"]], -1)
        self.assertEqual(constraints[idx["Mineral_VM_Penalty"]], -1)
        self.assertEqual(constraints[idx["Fixed Carbon"]], 1)
        self.assertEqual(constraints[idx["Prior_Physics_Anchor"]], 1)

    def test_physics_anchor_monotonicity_indian_coals(self):
        rng = np.random.default_rng(42)
        m = rng.uniform(1.0, 10.0, size=100)
        ash = rng.uniform(12.0, 45.0, size=100)
        vm = rng.uniform(15.0, 32.0, size=100)
        fc = 100.0 - (m + ash + vm)
        base_df = pd.DataFrame({"Moisture": m, "Standard Ash": ash, "Volatile Matter": vm, "Fixed Carbon": fc})

        plus_ash = base_df.copy()
        plus_ash["Standard Ash"] = plus_ash["Standard Ash"] + 5.0
        plus_ash["Fixed Carbon"] = plus_ash["Fixed Carbon"] - 5.0

        plus_moist = base_df.copy()
        plus_moist["Moisture"] = plus_moist["Moisture"] + 5.0
        plus_moist["Fixed Carbon"] = plus_moist["Fixed Carbon"] - 5.0

        f_base = build_proximate_features(base_df, include_region_basis=False)["Prior_Physics_Anchor"].to_numpy()
        f_ash = build_proximate_features(plus_ash, include_region_basis=False)["Prior_Physics_Anchor"].to_numpy()
        f_moist = build_proximate_features(plus_moist, include_region_basis=False)["Prior_Physics_Anchor"].to_numpy()

        self.assertTrue(np.all(f_ash < f_base))
        self.assertTrue(np.all(f_moist < f_base))


class TestV2EngineAndAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.engine = CoalGCVv2Engine(ROOT_DIR)
        # Warm up JIT/caches once
        cls.engine.predict_single(2.0, 22.0, 20.0, region="Jharia/Dhanbad", basis="equilibrated")

    def test_canonical_coals_realism_and_shap_reconciliation(self):
        cases = [
            ("Jharia Prime Coking", 1.8, 22.5, 19.5, "equilibrated", "Jharia/Dhanbad", (5900, 6900)),
            ("Indian Thermal G9/G10", 5.8, 25.5, 36.0, "equilibrated", "Other_India", (3900, 4900)),
            ("High-Ash Washery Middling", 4.5, 21.0, 48.0, "air_dried", "Jharia/Dhanbad", (2900, 3900)),
            ("US Low-Ash Bituminous", 3.0, 34.0, 7.5, "air_dried", "Global", (6600, 7700)),
        ]
        for label, m, vm, ash, basis, reg, (lo, hi) in cases:
            res = self.engine.predict_single(m, vm, ash, basis=basis, region=reg)
            gcv = res["prediction"]["gcv_kcal"]
            self.assertGreaterEqual(gcv, lo, f"{label} predicted {gcv} < {lo}")
            self.assertLessEqual(gcv, hi, f"{label} predicted {gcv} > {hi}")
            self.assertLess(res["prediction"]["ci_low"], gcv)
            self.assertGreater(res["prediction"]["ci_high"], gcv)
            shap_map = {f["name"]: f["shap"] for f in res["shap"]["features"]}
            shap_sum = sum(shap_map.values())
            self.assertAlmostEqual(shap_sum, res["baseline"]["net_delta"], places=1)
            self.assertAlmostEqual(res["baseline"]["gcv_kcal"] + shap_sum, gcv, places=1)
            self.assertGreater(shap_map["Fixed Carbon"], 0.0)
            self.assertGreater(shap_map["Volatile Matter"], 0.0)
            self.assertLess(shap_map["Standard Ash"], 0.0)
            self.assertLess(shap_map["Moisture"], 0.0)
            print(f"  [REALISM] {label:28s}: {gcv:7.1f} kcal/kg | CI95=[{res['prediction']['ci_low']:.0f}, {res['prediction']['ci_high']:.0f}] | {res['prediction']['cil_grade']}")

    def test_single_sample_latency_under_20ms(self):
        lats = []
        for _ in range(25):
            r = self.engine.predict_single(5.5, 24.5, 35.0, basis="equilibrated", region="Other_India")
            lats.append(r["prediction"]["latency_ms"])
        med = float(np.median(lats))
        p95 = float(np.percentile(lats, 95))
        print(f"  [LATENCY] Median: {med:.2f} ms | P95: {p95:.2f} ms")
        self.assertLess(med, 20.0)

    def test_empirical_100_sample_strict_monotonicity(self):
        rng = np.random.default_rng(2026)
        ash_pass, moist_pass = 0, 0
        for i in range(100):
            m = float(rng.uniform(0.8, 9.0))
            ash = float(rng.uniform(12.0, 50.0))
            vm = float(rng.uniform(16.0, 30.0))
            if m + ash + vm > 82.0:
                ash = 82.0 - m - vm
            reg = "Jharia/Dhanbad" if i % 2 == 0 else "Other_India"
            bas = "equilibrated" if i % 3 == 0 else "air_dried"

            r0 = self.engine.predict_single(m, vm, ash, basis=bas, region=reg)
            p0 = r0["prediction"]["gcv_kcal"]
            smap = {f["name"]: f["shap"] for f in r0["shap"]["features"]}
            self.assertGreater(smap["Fixed Carbon"], 0.0)
            self.assertGreater(smap["Volatile Matter"], 0.0)
            self.assertLess(smap["Standard Ash"], 0.0)
            self.assertLess(smap["Moisture"], 0.0)
            self.assertAlmostEqual(r0["baseline"]["gcv_kcal"] + sum(smap.values()), p0, places=1)
            p_ash = self.engine.predict_single(m, vm, ash + 5.0, basis=bas, region=reg)["prediction"]["gcv_kcal"]
            p_moist = self.engine.predict_single(m + 5.0, vm, ash, basis=bas, region=reg)["prediction"]["gcv_kcal"]
            if p_ash < p0:
                ash_pass += 1
            if p_moist < p0:
                moist_pass += 1
        print(f"  [MONOTONICITY] Ash+5%: {ash_pass}/100 | Moisture+5%: {moist_pass}/100")
        self.assertEqual(ash_pass, 100)
        self.assertEqual(moist_pass, 100)

    def test_fastapi_endpoints(self):
        from fastapi.testclient import TestClient
        import server

        client = TestClient(server.app)
        h = client.get("/api/health")
        self.assertEqual(h.status_code, 200)
        self.assertEqual(h.json()["status"], "ok")
        self.assertTrue(h.json()["strictly_proximate_only"])

        # Verify frontend HTML & v2 diagnostic plots serve cleanly
        idx = client.get("/")
        self.assertEqual(idx.status_code, 200)
        self.assertIn("coal-v2 Regime-Gated MoE", idx.text)
        self.assertEqual(client.get("/models/v2_shap_summary.png").status_code, 200)
        self.assertEqual(client.get("/models/v2_actual_vs_predicted.png").status_code, 200)

        # Verify zero runtime torch import in production engine
        src_code = open(os.path.join(ROOT_DIR, "src", "v2_engine.py"), "r", encoding="utf-8").read()
        self.assertNotIn("import torch", src_code)

        # Backward compatible payload (no basis/region)
        r_compat = client.post("/api/predict", json={
            "moisture": 5.5,
            "volatile_matter": 24.0,
            "ash": 35.0,
            "model_type": "normal",
        })
        self.assertEqual(r_compat.status_code, 200)
        d = r_compat.json()
        self.assertIn("gcv_kcal", d["prediction"])
        self.assertIn("cil_grade", d["prediction"])
        self.assertEqual(len(d["shap"]["features"]), 4)

        # Extended Indian Dhanbad payload
        r_jh = client.post("/api/predict", json={
            "moisture": 1.8,
            "volatile_matter": 22.5,
            "ash": 21.0,
            "basis": "equilibrated",
            "region": "Jharia/Dhanbad",
            "model_type": "bituminous",
        })
        self.assertEqual(r_jh.status_code, 200)
        self.assertEqual(r_jh.json()["prediction"]["region"], "Jharia/Dhanbad")

        # Invalid mass balance
        r_bad = client.post("/api/predict", json={
            "moisture": 25.0,
            "volatile_matter": 35.0,
            "ash": 50.0,
        })
        self.assertEqual(r_bad.status_code, 400)


if __name__ == "__main__":
    unittest.main()
