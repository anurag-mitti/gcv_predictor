"""
Comprehensive Phase 1-6 Verification & Stress-Test Suite:
  1. Basis Conversion & Mass Balance Closure
  2. 47-Feature Proximate Engineering & Physics Priors
  3. Canonical Coal Realism & Sign-Verified TreeSHAP Reconciliation
  4. Zero Train-Serving Skew across all 257 Held-Out Indian Test Rows + Error Percentiles
  5. 700-Perturbation Multi-Step Strict Partial-Dependence Monotonicity Stress Test
  6. Extreme Boundary, OOD Anomaly & Adversarial Input Torture Tests
  7. ASTM D3180 Basis Consistency & Region Fallback Stability
  8. Single-Sample CPU Latency (<20 ms) & 50-Request FastAPI Endpoint Matrix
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
        cls.engine.predict_single(2.0, 22.0, 20.0, region="Jharia/Dhanbad", basis="equilibrated")

    def _assert_shap_invariants(self, res):
        smap = {f["name"]: f["shap"] for f in res["shap"]["features"]}
        gcv = res["prediction"]["gcv_kcal"]
        base = res["baseline"]["gcv_kcal"]
        self.assertAlmostEqual(sum(smap.values()), res["baseline"]["net_delta"], places=1)
        self.assertAlmostEqual(base + sum(smap.values()), gcv, places=1)
        self.assertGreater(smap["Fixed Carbon"], 0.0)
        self.assertGreater(smap["Volatile Matter"], 0.0)
        self.assertLess(smap["Standard Ash"], 0.0)
        self.assertLess(smap["Moisture"], 0.0)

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
            self._assert_shap_invariants(res)
            print(f"  [REALISM] {label:28s}: {gcv:7.1f} kcal/kg | CI95=[{res['prediction']['ci_low']:.0f}, {res['prediction']['ci_high']:.0f}] | {res['prediction']['cil_grade']}")

    def test_zero_train_serving_skew_all_257_indian_test(self):
        v2_csv = pd.read_csv(os.path.join(ROOT_DIR, "data", "v2_indian_test_predictions_v2.csv"))
        diffs, ver_errs = [], []
        for _, r in v2_csv.iterrows():
            out = self.engine.predict_single(
                moisture=float(r["Moisture"]),
                volatile_matter=float(r["Volatile Matter"]),
                ash=float(r["Standard Ash"]),
                fixed_carbon=float(r["Fixed Carbon"]),
                basis=str(r["basis"]),
                region=str(r["region"]),
            )
            self._assert_shap_invariants(out)
            pred = out["prediction"]["gcv_kcal"]
            diffs.append(abs(pred - float(r["pred_v2"])))
            if r["source"] != "SirTNT_Indian_Coal_CSV":
                ver_errs.append(abs(pred - float(r["GCV"])))
        max_skew = float(np.max(diffs))
        med_err = float(np.median(ver_errs))
        pct_250 = float(np.mean(np.array(ver_errs) <= 250.0) * 100.0)
        print(f"  [SKEW & VERIFIED] Max Train-Serving Skew: {max_skew:.5f} kcal/kg | Verified Median AE: {med_err:.2f} kcal/kg | Within +-250 kcal: {pct_250:.1f}%")
        self.assertLess(max_skew, 0.02)
        self.assertLess(med_err, 65.0)
        self.assertGreaterEqual(pct_250, 95.0)

    def test_700_perturbation_multistep_strict_monotonicity(self):
        rng = np.random.default_rng(2026)
        passes = {"ash+1": 0, "ash+5": 0, "ash+10": 0, "m+1": 0, "m+5": 0, "m+10": 0, "fc+5_vs_ash": 0}
        for i in range(100):
            m = float(rng.uniform(0.8, 9.0))
            ash = float(rng.uniform(13.0, 44.0))
            vm = float(rng.uniform(16.0, 29.0))
            if m + ash + vm > 78.0:
                ash = 78.0 - m - vm
            reg = "Jharia/Dhanbad" if i % 2 == 0 else ("Other_India" if i % 3 == 0 else "Global")
            bas = "equilibrated" if i % 2 == 0 else "air_dried"

            r0 = self.engine.predict_single(m, vm, ash, basis=bas, region=reg)
            self._assert_shap_invariants(r0)
            p0 = r0["prediction"]["gcv_kcal"]

            if self.engine.predict_single(m, vm, ash + 1.0, basis=bas, region=reg)["prediction"]["gcv_kcal"] < p0:
                passes["ash+1"] += 1
            if self.engine.predict_single(m, vm, ash + 5.0, basis=bas, region=reg)["prediction"]["gcv_kcal"] < p0:
                passes["ash+5"] += 1
            if self.engine.predict_single(m, vm, ash + 10.0, basis=bas, region=reg)["prediction"]["gcv_kcal"] < p0:
                passes["ash+10"] += 1
            if self.engine.predict_single(m + 1.0, vm, ash, basis=bas, region=reg)["prediction"]["gcv_kcal"] < p0:
                passes["m+1"] += 1
            if self.engine.predict_single(m + 5.0, vm, ash, basis=bas, region=reg)["prediction"]["gcv_kcal"] < p0:
                passes["m+5"] += 1
            if self.engine.predict_single(m + 10.0, vm, ash, basis=bas, region=reg)["prediction"]["gcv_kcal"] < p0:
                passes["m+10"] += 1
            if self.engine.predict_single(m, vm, ash - 5.0, basis=bas, region=reg)["prediction"]["gcv_kcal"] > p0:
                passes["fc+5_vs_ash"] += 1

        print(f"  [700-PERTURBATION MONOTONICITY] {passes}")
        for k, v in passes.items():
            self.assertEqual(v, 100, f"Monotonicity failed for {k}: {v}/100")

    def test_extreme_boundaries_ood_and_invalid_rejections(self):
        extremes = [
            ("Anthracite High-FC", 1.2, 4.5, 4.0, "dry", "Global"),
            ("High-Moist Lignite", 38.0, 28.0, 10.0, "as_received", "Other_India"),
            ("Ultra-High-Ash Reject", 2.0, 15.0, 64.0, "equilibrated", "Jharia/Dhanbad"),
            ("Dry Zero Moisture", 0.0, 24.0, 30.0, "dry", "Other_India"),
            ("Tight Remainder Sum=99", 5.0, 24.0, 70.0, "air_dried", "Unknown"),
        ]
        for name, m, vm, ash, bas, reg in extremes:
            res = self.engine.predict_single(m, vm, ash, basis=bas, region=reg)
            gcv = res["prediction"]["gcv_kcal"]
            self.assertTrue(np.isfinite(gcv), f"{name} returned non-finite GCV")
            self.assertGreaterEqual(gcv, 400.0)
            self.assertLessEqual(gcv, 9200.0)
            self._assert_shap_invariants(res)

        # Extreme weird blend should trigger elevated Mahalanobis / OOD
        weird = self.engine.predict_single(35.0, 5.0, 55.0, basis="air_dried", region="Unknown")
        self.assertTrue(weird["ood"]["is_anomalous"])

        # Invalid inputs must raise ValueError cleanly
        invalid_cases = [
            (25.0, 35.0, 50.0, None),   # Sum > 100
            (-1.0, 20.0, 20.0, None),   # Negative M
            (5.0, 20.0, 75.0, None),    # Ash > 70
            (5.0, 0.2, 20.0, None),     # VM < 1.0
            (5.0, 25.0, 30.0, 55.0),    # Mass balance mismatch (sum=115)
        ]
        for m, vm, ash, fc in invalid_cases:
            with self.assertRaises(ValueError):
                self.engine.predict_single(m, vm, ash, fixed_carbon=fc)

    def test_astm_basis_conversion_consistency(self):
        rng = np.random.default_rng(77)
        rel_diffs = []
        for _ in range(50):
            m = float(rng.uniform(2.0, 11.0))
            ash = float(rng.uniform(12.0, 48.0))
            vm = float(rng.uniform(18.0, 32.0))
            fc = 100.0 - (m + ash + vm)
            r_eq = self.engine.predict_single(m, vm, ash, fc, basis="equilibrated", region="Other_India")
            dry_in = convert_proximate_basis(m, ash, vm, fc, r_eq["prediction"]["gcv_kcal"], "equilibrated", "dry")
            r_dry = self.engine.predict_single(0.0, dry_in["vm"], dry_in["ash"], dry_in["fc"], basis="dry", region="Other_India")
            rel = abs(r_dry["prediction"]["gcv_kcal"] - dry_in["gcv_kcal"]) / dry_in["gcv_kcal"] * 100.0
            rel_diffs.append(rel)
        med_rel = float(np.median(rel_diffs))
        print(f"  [BASIS CONSISTENCY] 50-coal EQ->Dry Median Relative Diff: {med_rel:.2f}%")
        self.assertLess(med_rel, 3.5)

    def test_single_sample_latency_under_20ms(self):
        lats = []
        for _ in range(25):
            r = self.engine.predict_single(5.5, 24.5, 35.0, basis="equilibrated", region="Other_India")
            lats.append(r["prediction"]["latency_ms"])
        med = float(np.median(lats))
        p95 = float(np.percentile(lats, 95))
        print(f"  [LATENCY] Median: {med:.2f} ms | P95: {p95:.2f} ms")
        self.assertLess(med, 20.0)

    def test_fastapi_endpoints_and_50_request_matrix(self):
        from fastapi.testclient import TestClient
        import server

        client = TestClient(server.app)
        h = client.get("/api/health")
        self.assertEqual(h.status_code, 200)
        self.assertEqual(h.json()["status"], "ok")
        self.assertTrue(h.json()["strictly_proximate_only"])

        idx = client.get("/")
        self.assertEqual(idx.status_code, 200)
        self.assertIn("coal-v2 Regime-Gated MoE", idx.text)
        self.assertEqual(client.get("/models/v2_shap_summary.png").status_code, 200)
        self.assertEqual(client.get("/models/v2_actual_vs_predicted.png").status_code, 200)

        src_code = open(os.path.join(ROOT_DIR, "src", "v2_engine.py"), "r", encoding="utf-8").read()
        self.assertNotIn("import torch", src_code)

        # Backward compatible payload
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
        self._assert_shap_invariants(d)

        # 50-request matrix across all bases, regions, and Indian/Global ash regimes
        rng = np.random.default_rng(999)
        bases = ["equilibrated", "air_dried", "as_received", "dry"]
        regions = ["Jharia/Dhanbad", "Raniganj", "Other_India", "Global", "Unknown"]
        for i in range(50):
            bas = bases[i % len(bases)]
            reg = regions[i % len(regions)]
            m = 0.0 if bas == "dry" else float(rng.uniform(1.0, 12.0))
            ash = float(rng.uniform(6.0, 58.0))
            vm = float(rng.uniform(15.0, 32.0))
            if m + ash + vm > 90.0:
                ash = 90.0 - m - vm
            resp = client.post("/api/predict", json={
                "moisture": round(m, 2),
                "volatile_matter": round(vm, 2),
                "ash": round(ash, 2),
                "basis": bas,
                "region": reg,
                "model_type": "bituminous" if reg == "Jharia/Dhanbad" else "normal",
            })
            self.assertEqual(resp.status_code, 200)
            body = resp.json()
            self._assert_shap_invariants(body)
            self.assertLess(body["prediction"]["ci_low"], body["prediction"]["gcv_kcal"])
            self.assertGreater(body["prediction"]["ci_high"], body["prediction"]["gcv_kcal"])

        # Invalid mass balance returns 400
        r_bad = client.post("/api/predict", json={
            "moisture": 25.0,
            "volatile_matter": 35.0,
            "ash": 50.0,
        })
        self.assertEqual(r_bad.status_code, 400)


if __name__ == "__main__":
    unittest.main()
