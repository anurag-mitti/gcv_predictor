"""
AUDIT 2: Coal Physics & Geochemical Invariant Stress Test.
Uses Hypothesis property-based fuzzing (500+ randomized Indian/Dhanbad/Global proximate profiles)
plus targeted adversarial searches for:
  1. Ash & Moisture strict monotonicity loopholes (+1%, +5%, +10%) across all bases & regions
  2. Physical bound violations (GCV <= 0, GCV > 8800, NaN/Inf) and non-smooth regime cliffs (>1500 kcal/kg per 0.5% delta)
  3. Mass balance edge cases (90%, 99.5%, 100%, 100.5%, 115%, FC=None) and basis round-trip invertibility (atol=1e-4)
"""

import os
import sys
import unittest
import numpy as np
from hypothesis import given, settings, strategies as st

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from src.data_harvest.basis_converter import convert_proximate_basis
from src.v2_engine import CoalGCVv2Engine

ENGINE = CoalGCVv2Engine(ROOT_DIR)


class Audit2PhysicsInvariants(unittest.TestCase):
    def test_1_hypothesis_500_monotonicity_ash_and_moisture(self):
        stats = {
            "total": 0,
            "ash_viol_1": [], "ash_viol_5": [], "ash_viol_10": [],
            "m_viol_1": [], "m_viol_5": [], "m_viol_10": [],
            "oob_high": [], "oob_low": [],
        }

        @settings(max_examples=500, deadline=None)
        @given(
            m=st.floats(min_value=0.5, max_value=25.0, allow_nan=False, allow_infinity=False),
            vm=st.floats(min_value=8.0, max_value=45.0, allow_nan=False, allow_infinity=False),
            ash=st.floats(min_value=3.0, max_value=55.0, allow_nan=False, allow_infinity=False),
            basis=st.sampled_from(["equilibrated", "air_dried", "as_received", "dry"]),
            region=st.sampled_from(["Jharia/Dhanbad", "Raniganj", "Other_India", "Global", "Unknown"]),
        )
        def prop(m, vm, ash, basis, region):
            # Reserve at least 12% FC so +10% Ash / Moisture perturbations remain valid coals
            if basis == "dry":
                m = 0.0
            if m + vm + ash > 85.0:
                return
            stats["total"] += 1
            p0 = ENGINE.predict_single(m, vm, ash, basis=basis, region=region)["prediction"]["gcv_kcal"]
            if p0 <= 0:
                stats["oob_low"].append((m, vm, ash, basis, region, p0))
            if p0 > 8800.0:
                stats["oob_high"].append((m, vm, ash, basis, region, p0))

            for delta, key in [(1.0, "ash_viol_1"), (5.0, "ash_viol_5"), (10.0, "ash_viol_10")]:
                p1 = ENGINE.predict_single(m, vm, ash + delta, basis=basis, region=region)["prediction"]["gcv_kcal"]
                if p1 >= p0:
                    stats[key].append((p1 - p0, m, vm, ash, basis, region, p0, p1))

            if basis != "dry":
                for delta, key in [(1.0, "m_viol_1"), (5.0, "m_viol_5"), (10.0, "m_viol_10")]:
                    p1 = ENGINE.predict_single(m + delta, vm, ash, basis=basis, region=region)["prediction"]["gcv_kcal"]
                    if p1 >= p0:
                        stats[key].append((p1 - p0, m, vm, ash, basis, region, p0, p1))

        prop()
        n = stats["total"]
        print(f"\n[AUDIT-2.1 HYPOTHESIS 500] Evaluated n={n} valid multi-basis/multi-region coal simplex points")
        for k in ["ash_viol_1", "ash_viol_5", "ash_viol_10", "m_viol_1", "m_viol_5", "m_viol_10"]:
            viols = sorted(stats[k], key=lambda x: -x[0])
            print(f"  {k:12s}: {len(viols)}/{n} violations ({(len(viols)/max(1,n))*100:.2f}%)")
            for v in viols[:3]:
                print(f"    WORST: diff=+{v[0]:.2f} | M={v[1]:.2f}, VM={v[2]:.2f}, A={v[3]:.2f}, basis={v[4]}, reg={v[5]} ({v[6]:.1f}->{v[7]:.1f})")
        print(f"  Bounds: GCV<=0 count={len(stats['oob_low'])}, GCV>8800 count={len(stats['oob_high'])}")
        for ex in stats["oob_high"][:5]:
            print(f"    GCV>8800 EX: M={ex[0]:.2f}, VM={ex[1]:.2f}, A={ex[2]:.2f}, basis={ex[3]}, reg={ex[4]} -> {ex[5]:.1f}")

        total_viols = sum(len(stats[k]) for k in ["ash_viol_1", "ash_viol_5", "ash_viol_10", "m_viol_1", "m_viol_5", "m_viol_10"])
        self.assertEqual(total_viols, 0, f"Detected {total_viols} monotonicity violations under Hypothesis fuzzing!")
        self.assertEqual(len(stats["oob_low"]), 0)
        self.assertEqual(len(stats["oob_high"]), 0, f"Found {len(stats['oob_high'])} GCV > 8800 kcal/kg bound violations!")

    def test_2_adversarial_discontinuity_and_bound_search(self):
        # Scan densely over [M, VM, Ash] grid including M=2.0% (CFRI step) and M=2.5% / FR=1.65 (MoE gate step)
        cliffs = []
        oob_high = []
        rng = np.random.default_rng(7)
        for _ in range(400):
            m = float(rng.uniform(0.5, 12.0))
            vm = float(rng.uniform(5.0, 42.0))
            ash = float(rng.uniform(1.0, 62.0))
            if m + vm + ash > 97.0:
                continue
            for reg in ["Other_India", "Jharia/Dhanbad"]:
                p0 = ENGINE.predict_single(m, vm, ash, basis="equilibrated", region=reg)["prediction"]["gcv_kcal"]
                if p0 > 8800.0 or p0 <= 0 or not np.isfinite(p0):
                    oob_high.append((m, vm, ash, reg, p0))
                for dm, dvm, da in [(0.5, 0, 0), (0, 0.5, 0), (0, 0, 0.5)]:
                    if m + dm + vm + dvm + ash + da < 99.0:
                        p1 = ENGINE.predict_single(m + dm, vm + dvm, ash + da, basis="equilibrated", region=reg)["prediction"]["gcv_kcal"]
                        if abs(p1 - p0) > 1500.0:
                            cliffs.append((abs(p1 - p0), m, vm, ash, dm, dvm, da, reg, p0, p1))

        # Targeted test right across CFRI 2.0% threshold & MoE 2.5% / FR=1.65 gate switch
        for m_lo, m_hi in [(1.95, 2.05), (2.45, 2.55)]:
            p_lo = ENGINE.predict_single(m_lo, 22.0, 22.0, basis="equilibrated", region="Other_India")["prediction"]["gcv_kcal"]
            p_hi = ENGINE.predict_single(m_hi, 22.0, 22.0, basis="equilibrated", region="Other_India")["prediction"]["gcv_kcal"]
            print(f"  [REGIME BOUNDARY M={m_lo}->{m_hi}]: {p_lo:.2f} -> {p_hi:.2f} (diff={p_hi - p_lo:+.2f})")
            if p_hi >= p_lo:
                cliffs.append((p_hi - p_lo, m_lo, 22.0, 22.0, m_hi - m_lo, 0, 0, "Other_India_Step", p_lo, p_hi))

        print(f"\n[AUDIT-2.2 CLIFFS & BOUNDS] Cliffs(>1500 or regime flip)={len(cliffs)}, OOB={len(oob_high)}")
        for c in cliffs[:5]:
            print("  CLIFF/FLIP:", c)
        self.assertEqual(len(cliffs), 0, f"Detected {len(cliffs)} discontinuities/regime-gate flips!")
        self.assertEqual(len(oob_high), 0, f"Detected {len(oob_high)} physical bound (>8800/<=0) violations!")

    def test_3_mass_balance_and_basis_round_trip_invertibility(self):
        # Mass balance edge cases:
        # 90% sum with FC=None -> should auto-compute FC=100-(M+A+VM) OR handle cleanly? Note 90% + omitted FC=10% valid if FC omitted,
        # whereas 90% explicit sum (M=5, A=35, VM=25, FC=25 -> sum=90) must be rejected (tolerance=2.5%)!
        r_90_explicit = None
        try:
            r_90_explicit = ENGINE.predict_single(5.0, 25.0, 35.0, fixed_carbon=25.0)
        except ValueError:
            pass
        self.assertIsNone(r_90_explicit, "Failed to reject explicit 90% mass balance!")

        # 99.5% sum (within +-2.5% tolerance -> accepted) & 100.0% sum
        r_995 = ENGINE.predict_single(5.0, 25.0, 35.0, fixed_carbon=34.5)
        self.assertTrue(np.isfinite(r_995["prediction"]["gcv_kcal"]))

        # 100.5% sum -> Note: tolerance=2.5 allows 100.5%! Hostile audit checks if >100.0% slips through without clamping/error
        r_1005 = ENGINE.predict_single(5.0, 25.0, 35.0, fixed_carbon=35.5)
        print(f"\n[AUDIT-2.3 MASS BALANCE] sum=100.5% accepted! pred={r_1005['prediction']['gcv_kcal']} (tolerance=2.5 allows >100%)")

        # 115% sum must reject
        with self.assertRaises(ValueError):
            ENGINE.predict_single(10.0, 30.0, 40.0, fixed_carbon=35.0)

        # Round-trip basis invertibility at STRICT atol=1e-4 (note basis_converter rounds to 4 decimals for M,A,VM,FC and 2 decimals for GCV!)
        dry = convert_proximate_basis(6.4, 34.2, 23.7, 35.7, 4512.0, "as_received", "dry")
        back = convert_proximate_basis(dry["moisture"], dry["ash"], dry["vm"], dry["fc"], dry["gcv_kcal"], "dry", "as_received", target_moisture=6.4)
        diff_gcv = abs(back["gcv_kcal"] - 4512.0)
        diff_ash = abs(back["ash"] - 34.2)
        print(f"  [ROUND-TRIP INVERTIBILITY] AR->Dry->AR diffs: Ash={diff_ash:.6f}%, GCV={diff_gcv:.6f} kcal/kg (required atol=1e-4)")
        self.assertLessEqual(diff_ash, 1e-4, f"Ash round-trip error {diff_ash} > 1e-4 due to intermediate rounding!")
        self.assertLessEqual(diff_gcv, 1e-4, f"GCV round-trip error {diff_gcv} > 1e-4 due to round(..., 2) in basis_converter.py!")


if __name__ == "__main__":
    unittest.main()
