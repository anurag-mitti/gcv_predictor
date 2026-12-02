# ARTIFACT 06 — Verification, Latency & Integration Report (`v2`)

**Workspace:** `A:\DEV\projectz\coal-v2` (Branch: `exp/coal-gcv-v2`)  
**Production Inference Module:** [src/v2_engine.py](file:///A:/DEV/projectz/coal-v2/src/v2_engine.py) (`CoalGCVv2Engine`, model bundle `models/v2_production_bundle.joblib`)  
**API & Frontend Integration:** [server.py](file:///A:/DEV/projectz/coal-v2/server.py) (`FastAPI`), [api/index.py](file:///A:/DEV/projectz/coal-v2/api/index.py), [static/index.html](file:///A:/DEV/projectz/coal-v2/static/index.html)

---

## 1. Automated Verification Results (`pytest -v -s tests/test_v2_physics_and_api.py`)
Executed on clean post-edit codebase (`12 passed, 0 failed, 0 skipped in 12.08s`):

| Test Case | Scope Verified | Observed Outcome |
|---|---|---|
| `test_gcv_unit_conversions` | `kcal/kg`, `MJ/kg` (`×238.8458966275`), `kJ/kg` | **PASSED** |
| `test_basis_label_normalization` | `Equilibrated`, `Air-Dried`, `As-Received`, `Dry` aliases | **PASSED** |
| `test_astm_basis_round_trip` | ASTM D3180 `equilibrated <-> dry` round-trip closure (`sum=100%`) | **PASSED** |
| `test_mass_balance_reconciliation` | `FC = 100 - (M + A + VM)` computation & violation rejection | **PASSED** |
| `test_region_tag_hierarchy` | Dhanbad/Jharia, Raniganj, Other_India, Global, Unknown fallback | **PASSED** |
| `test_cil_grade_cutoffs` | Coal India Limited G1 (`>7000`) through Below G17 (`<=2200`) | **PASSED** |
| `test_feature_shape_no_nan_and_constraints` | 47 proximate features, finite/non-NaN invariants, monotonicity signs | **PASSED** |
| `test_physics_anchor_monotonicity_indian_coals` | Anchor strict decrease on 100 coals for `+5% Ash` & `+5% Moisture` | **PASSED (`100/100`)** |
| `test_canonical_coals_realism_and_shap_reconciliation` | Realism across 4 benchmark coals + exact SHAP sum = `net_delta` | **PASSED** |
| `test_empirical_100_sample_strict_monotonicity` | End-to-end `CoalGCVv2Engine` strict decrease (`+5% Ash`, `+5% Moisture`) | **PASSED (`100/100`, `100/100`)** |
| `test_single_sample_latency_under_20ms` | 25 live `predict_single` calls on CPU | **PASSED (`Median = 17.45 ms`, `P95 = 18.64 ms`)** |
| `test_fastapi_endpoints` | `/api/health`, backward-compat `/api/predict`, Jharia request, HTTP 400 guard | **PASSED** |

---

## 2. Canonical Coal Realism Benchmark Outputs (`CoalGCVv2Engine`)

| Sample Profile | Inputs (`M / VM / Ash %`) | Basis & Region | Predicted GCV | 95% Conformal CI | CIL Grade |
|---|---|---|---:|---|---|
| **Jharia Prime Coking** | `1.8 / 22.5 / 19.5` | Equilibrated, Jharia/Dhanbad | **`6544.4 kcal/kg`** | `[6346, 6743]` | **G3** |
| **Indian Thermal** | `5.8 / 25.5 / 36.0` | Equilibrated, Other_India | **`4231.0 kcal/kg`** | `[4029, 4433]` | **G11** |
| **High-Ash Washery Middling** | `4.5 / 21.0 / 48.0` | Air-Dried, Jharia/Dhanbad | **`3359.0 kcal/kg`** | `[3153, 3565]` | **G14** |
| **US Low-Ash Bituminous** | `3.0 / 34.0 / 7.5` | Air-Dried, Global | **`7228.2 kcal/kg`** | `[7035, 7422]` | **G1** |

---

## 3. API & UI Upgrade Summary
- **Backend ([server.py](file:///A:/DEV/projectz/coal-v2/server.py) + [src/v2_engine.py](file:///A:/DEV/projectz/coal-v2/src/v2_engine.py)):**
  - Strictly Proximate-Only at inference (`moisture`, `volatile_matter`, `ash`, optional `fixed_carbon`, `basis`, `region`, plus backward-compatible `model_type`).
  - Replaced synthetic `compute_local_metrics` and heuristic waterfall weights with nearest real Indian laboratory neighbor error tracking and exact XGBoost `pred_contribs=True` TreeSHAP + Majumder physical slope decomposition reconciled exactly to `prediction.gcv_kcal - baseline.gcv_kcal`.
  - Computes locally-weighted Split Conformal 90%/95% intervals, Mahalanobis + borderline IsolationForest OOD flags, CIL G1–G17 Grade with boundary proximity warnings, and ASTM D3180 dry/equilibrated basis conversions.
- **Frontend ([static/index.html](file:///A:/DEV/projectz/coal-v2/static/index.html)):**
  - Added live **Reporting Basis** and **Coalfield / Region** selectors wired into `/api/predict`, expanded `Standard Ash (%)` slider max to `68%` for high-ash Indian washery coals, and added live **CIL Grade** and **95% Conformal CI** header pills.
- **Isolation Check:** `A:\DEV\projectz\coal` (`main`) remains completely untouched.
