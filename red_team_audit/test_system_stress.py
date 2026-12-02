"""
AUDIT 5: Adversarial Fuzzing, API/CLI Robustness & Concurrency Load Stress Test.
Checks:
  1. Malformed / fuzz inputs against Engine and FastAPI (strings, None, NaN, Inf, negatives,
     0/0/0/0, missing keys, 1e12, Unicode, invalid basis strings)
  2. Strict determinism over 20 repeated calls
  3. 600-call concurrent stress test (ThreadPoolExecutor) measuring p50/p95/p99 latency & RSS memory
"""

import os
import sys
import time
import tracemalloc
import unittest
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from fastapi.testclient import TestClient

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import server
from src.v2_engine import CoalGCVv2Engine


class Audit5SystemStress(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.eng = CoalGCVv2Engine(ROOT_DIR)
        cls.client = TestClient(server.app)

    def test_1_adversarial_input_and_api_fuzzing(self):
        bad_payloads = [
            {"moisture": -5.0, "volatile_matter": 25.0, "ash": 20.0},
            {"moisture": 0.0, "volatile_matter": 0.0, "ash": 0.0},
            {"moisture": "abc", "volatile_matter": 25.0, "ash": 20.0},
            {"moisture": None, "volatile_matter": 25.0, "ash": 20.0},
            {"moisture": 5.0, "volatile_matter": 25.0},  # missing ash
            {"moisture": 1e12, "volatile_matter": 25.0, "ash": 20.0},
            {"moisture": "NaN", "volatile_matter": 25.0, "ash": 20.0},
            {"moisture": "५.५", "volatile_matter": 25.0, "ash": 20.0},
            {"moisture": 5.0, "volatile_matter": 25.0, "ash": 35.0, "fixed_carbon": 50.0},
            {"moisture": 5.0, "volatile_matter": 25.0, "ash": 35.0, "basis": "MJ/kg"},  # garbage basis
        ]
        print("\n[AUDIT-5.1 API FUZZING]")
        silent_passes = []
        for idx, p in enumerate(bad_payloads):
            resp = self.client.post("/api/predict", json=p)
            print(f"  Payload #{idx} {p} -> HTTP {resp.status_code}")
            self.assertNotEqual(resp.status_code, 500, f"Unhandled 500 Internal Server Error on {p}")
            if resp.status_code == 200:
                silent_passes.append((idx, p, resp.json()["prediction"]["basis"]))

        # Garbage basis ("MJ/kg") silently falling back to "air_dried" instead of HTTP 400/422 is a real validation loophole!
        self.assertEqual(
            len(silent_passes),
            0,
            f"Bad payloads silently accepted with HTTP 200 instead of 400/422 validation error: {silent_passes}",
        )

    def test_2_strict_determinism_20_runs(self):
        refs = []
        for _ in range(20):
            res = self.eng.predict_single(4.8, 23.2, 34.5, basis="equilibrated", region="Jharia/Dhanbad")
            refs.append((res["prediction"]["gcv_kcal"], res["prediction"]["ci_low"], res["prediction"]["ci_high"]))
        gcvs = [r[0] for r in refs]
        self.assertEqual(max(gcvs) - min(gcvs), 0.0, f"Non-deterministic variance: {max(gcvs) - min(gcvs)}")
        print("\n[AUDIT-5.2 DETERMINISM] 20 repeated calls identical (max drift = 0.0000 kcal/kg)")

    def test_3_concurrent_600_call_stress_and_memory(self):
        tracemalloc.start()
        _, mem_before = tracemalloc.get_traced_memory()

        rng = np.random.default_rng(12345)
        inputs = []
        for i in range(600):
            m = float(rng.uniform(1.0, 12.0))
            a = float(rng.uniform(8.0, 58.0))
            vm = float(rng.uniform(15.0, 32.0))
            if m + a + vm > 90.0:
                a = 90.0 - m - vm
            inputs.append((m, vm, a, "equilibrated" if i % 2 == 0 else "air_dried", "Jharia/Dhanbad" if i % 3 == 0 else "Other_India"))

        def worker(arg):
            m, vm, a, bas, reg = arg
            t0 = time.perf_counter()
            out = self.eng.predict_single(m, vm, a, basis=bas, region=reg)
            dt = (time.perf_counter() - t0) * 1000.0
            return dt, out["prediction"]["gcv_kcal"]

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(worker, inputs))

        _, mem_after = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        lats = np.array([r[0] for r in results])
        vals = np.array([r[1] for r in results])
        self.assertTrue(np.isfinite(vals).all())
        p50, p95, p99 = float(np.percentile(lats, 50)), float(np.percentile(lats, 95)), float(np.percentile(lats, 99))
        mem_delta_mb = (mem_after - mem_before) / (1024 * 1024)
        print(f"\n[AUDIT-5.3 600-CALL CONCURRENT STRESS] p50={p50:.2f} ms | p95={p95:.2f} ms | p99={p99:.2f} ms | Peak Traced Delta={mem_delta_mb:.2f} MB")
        self.assertLess(p95, 120.0)


if __name__ == "__main__":
    unittest.main()
