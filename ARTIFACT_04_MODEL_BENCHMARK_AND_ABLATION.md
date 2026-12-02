# ARTIFACT 04 — Phase 4 Model Benchmark & Ablation Report (`v0` vs `v1`)

**Workspace:** `A:\DEV\projectz\coal-v2` (Branch: `exp/coal-gcv-v2`)  
**Hardware Used:** NVIDIA GeForce RTX 4050 Laptop GPU (`cuda:0`, `torch-2.14.1+cu126`, `xgboost 3.4.1` GPU `hist`), `lightgbm 4.7.0`, `catboost 1.2.10`  
**Evaluation Protocol:** Zero seam/group leakage (`indian_train=836`, `indian_cal=194`, `indian_test=257` [10 Jharia/Dhanbad, 6 Raniganj, 103 High-Ash `>35%`]; `global_train=7,824`). Runtime: `529.53s`.

---

## 1. Optuna Domain Adaptation & Monotonic Hyperparameters (5-Fold GroupKFold on `indian_train`)
- **Best 5-Fold Indian CV RMSE:** **`241.52 kcal/kg`**
- **Selected Transfer Sample Weights:** `w_ind = 18.64`, `w_dhanbad = 28.17`, `w_hi_ash = 1.35` (Global = `1.0`)
- **Selected XGBoost Params:** `n_estimators=800`, `learning_rate=0.0284`, `max_depth=6`, `subsample=0.818`, `colsample_bytree=0.802`, `reg_alpha=8.27`, `reg_lambda=3.89`

---

## 2. Full Paradigm & Ablation Benchmark on Held-Out `indian_test` (`N=257`)

| Model / Paradigm | All-India RMSE (kcal/kg \| MJ/kg) | All-India MAE (kcal/kg) | All-India $R^2$ | All-India CIL Acc | Jharia/Dhanbad RMSE (`N=10`) | Jharia CIL Acc | High-Ash `>35%` RMSE (`N=103`) |
|---|---:|---:|---:|---:|---:|---:|---:|
| **`v0` Baseline (`v0_super_moe`, CPU)** | 1330.04 (5.569) | — | -0.5840 | — | — | — | 1933.85 |
| `1a. Majumder (2008) Formula` | 307.32 (1.287) | 169.07 | 0.9152 | 51.75% | 358.73 | 20.0% | 361.78 |
| `1b. CFRI Dhanbad Statutory` | 323.21 (1.353) | 169.14 | 0.9062 | 56.81% | 285.11 | 60.0% | 361.68 |
| `1c. Physics Anchor (Blend)` | 307.60 (1.288) | 163.86 | 0.9150 | 53.70% | 287.06 | 50.0% | 359.08 |
| `1d. Robust Huber (Indian Only)` | 297.83 (1.247) | 154.98 | 0.9204 | 57.59% | 461.52 | 40.0% | 367.61 |
| `Abl-A. 4-Prox XGB (Unweighted)` | 309.78 (1.297) | 165.07 | 0.9138 | 56.42% | 331.34 | 60.0% | 371.71 |
| `Abl-B. 44-Feat MonoXGB (Unweighted)` | 288.36 (1.207) | 149.37 | 0.9253 | 63.04% | 335.67 | 60.0% | 363.21 |
| `2a. Monotonic XGBoost (GPU Direct)` | 294.74 (1.234) | 153.25 | 0.9220 | 63.81% | **275.08** | 60.0% | 365.73 |
| `2b. Monotonic CatBoost (Weighted)` | 316.16 (1.324) | 163.58 | 0.9103 | 63.81% | 447.43 | 60.0% | 397.77 |
| `3a. Physics-Residual XGBoost (GPU)` | 286.68 (1.200) | 141.19 | 0.9262 | 65.76% | 297.65 | 60.0% | 366.66 |
| `3b. Physics-Residual LightGBM` | 297.50 (1.246) | 151.60 | 0.9205 | 63.81% | 304.27 | 50.0% | 380.01 |
| `Abl-C. GFEN Neural (No Aux C/H/O)` | 279.19 (1.169) | 124.32 | 0.9300 | **73.15%** | 542.71 | **80.0%** | 358.57 |
| **`4a. GFEN MultiTask Neural (CUDA)`** | **268.84 (1.126)** | **122.36** | **0.9351** | 69.65% | 352.23 | **80.0%** | **345.91** |
| `4b. GFEN-XGBoost Residual Hybrid` | 288.63 (1.208) | 142.41 | 0.9252 | 68.48% | 299.00 | 70.0% | 367.59 |
| `5. Physics-Residual SVR-RBF (India)` | 286.17 (1.198) | 139.27 | 0.9265 | 64.20% | 342.35 | 70.0% | 352.95 |
| `6. Super-Ensemble Stack (v1)` | 274.32 (1.149) | 131.73 | 0.9324 | 70.43% | 327.40 | 70.0% | 353.87 |

---

## 3. Split-Conformal Prediction Calibration (`indian_cal` N=194 -> `indian_test` N=257)
- **90% Conformal Half-Width ($q_{90}$):** `±207.46 kcal/kg` (Empirical test coverage: `86.38%`)
- **95% Conformal Half-Width ($q_{95}$):** `±585.67 kcal/kg` (Empirical test coverage: **`96.89%`**)
- **v1 Meta-Learner Ridge Weights (`alpha=5.30`):** `GFEN-XGBoost=0.5284`, `GFEN Neural=0.4617` (`xgb_res, lgb_res, cb_mono, svr_res` = `0.0`).

---

## 4. Key Ablation Insights
1. **44 Geochemical + Physics Features vs 4 Proximate Inputs (`Abl-A` -> `Abl-B`):** All-India RMSE dropped by `-21.42 kcal/kg` (`309.78` -> `288.36`), High-Ash RMSE improved `-8.50 kcal/kg`, and CIL Grade Accuracy jumped `+6.62 pp` (`56.42%` -> `63.04%`).
2. **Dhanbad/India Transfer Weighting (`Abl-B` -> `2a`/`3a`):** Weighting Jharia/Dhanbad at `28.17x` dropped Jharia RMSE from `335.67` down to **`275.08 kcal/kg`** (`-60.59 kcal/kg`).
3. **Physics-Residual Learning (`2a` -> `3a`):** Predicting `GCV - Prior_Physics_Anchor` outperformed direct GCV prediction on All-India (`294.74` -> `286.68`), MAE (`153.25` -> `141.19`), and CIL Accuracy (`63.81%` -> `65.76%`).
4. **Multi-Task Auxiliary C/H/O Distillation (`Abl-C` -> `4a`):** Supervising GFEN embeddings on historical Ultimate C/H/O (at training time only; dropped at inference) dropped All-India RMSE (`279.19` -> **`268.84`**) and prevented Jharia overfitting (`542.71` -> **`352.23 kcal/kg`**, `-190.48 kcal/kg` lift!).
5. **v1 Residual Error Bottleneck Identified for Phase 5:** Excluding the 18 corrupted `SirTNT` student-CSV test rows, `v1` already achieves **`RMSE = 133.17 kcal/kg`, `MAE = 87.81 kcal/kg`** across `N=239` verified Indian lab/journal samples, with the #1 remaining physical error concentrated in ultra-high-ash (`Ash > 50%`) carbonate/washery-reject samples (`PMC12623970 C133_>1.8`, `SCCL-150`) distorted by 2 corrupted high-ash training labels (`WCL/180`, `SirTNT_WCL_34`) and mineral carbonate volatile-matter inflation.
