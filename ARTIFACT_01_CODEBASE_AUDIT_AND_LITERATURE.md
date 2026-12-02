# ARTIFACT 01: Codebase Audit, Baseline v0 Benchmark & Literature/GitHub Reconnaissance

**Workspace:** `A:\DEV\projectz\coal-v2` (Branch: `exp/coal-gcv-v2`)  
**Hardware Observed (`nvidia-smi`):** NVIDIA GeForce RTX 4050 Laptop GPU (`6141 MiB` VRAM, CUDA 13.1). *Note: Currently occupied by external user process PID 24480 (3185 MiB / 76% GPU-Util); no GPU training executed without explicit user authorization.*  
**Python Environment:** `A:\DEV\projectz\coal-v2\venv\Scripts\python.exe` (`Python 3.13.14`)

---

## 1. Existing Codebase Audit (`v0` Architecture)

### 1.1 Pipeline Components Inspected
| File | Role | Key Findings / Flaws Identified |
| :--- | :--- | :--- |
| `src/preprocess.py` | Raw CSV cleaning (`CQ20261065053.CSV` -> `processed_coal.csv`) | **CRITICAL FLAW:** Sequential `1.5 * IQR` outlier removal applied to `Standard Ash` across a predominantly low-ash U.S. distribution (`Q3 = 13.925%`) silently truncated **all samples above `27.26%` Ash** (dropping max Ash from `55%` to `27.26%` and discarding 321 real high-ash rows). Also fits `KNNImputer(n_neighbors=5)` across the full dataset before K-Fold splitting, causing cross-fold distribution leakage. No basis harmonization despite raw CSV containing `EQ Moisture`, `Air Dry Loss`, and `Residual Moisture`. |
| `src/preprocess_bituminous.py` | Bituminous subset extraction (`processed_coal_bituminous.csv`, $N=4,494$) | Same `1.5 * IQR` truncation limits max Ash to `26.4%`. Global `KNNImputer` fitted before CV splits. |
| `src/moe_pipeline.py` | `compute_engineered_features()` + `MoEPipeline` | Engineers 8 derived features (`Combustible_Fraction`, `Inert_Ballast`, `Ballast_Combustible_Ratio`, `FC_x_VM`, `Ash_x_M`, `Volatile_in_Combustibles`, `Ash_FC_Ratio`, `Thermal_Inert_Factor`) on top of 5 base columns (13 total). **Gaps:** No Aitchison compositional transforms (CLR/ILR), no Dry / Dry-Ash-Free normalization (`VM_daf`, `A_db`, `FC_db`), no empirical physics priors (`Majumder`, `CIMFR`, `Mazumdar`, `Goutal`), no basis or region inputs, and **zero monotonicity enforcement**. |
| `scripts/train_super_pipeline.py` | Trains Universal + Bituminous Tri-GBDT stacks + Random Forest ASTM Gate (`models/super_moe_pipeline.joblib`) | Base GBDTs (`CatBoost`, `XGBoost`, `LightGBM`) lack monotonic constraints (`monotone_constraints` exists only in standalone unused `models/monotonic_gcv_model.joblib`). `RidgeCV` meta-learner does **not** enforce non-negative weights (`positive=True`). Gating target uses raw `FC < 86` & `VM >= 14` rather than dry-mineral-matter-free (dmmf) ASTM thresholds. |
| `scripts/benchmark_unseen_transfer.py` | Benchmarks `v1` (`ensemble_gcv.joblib`) vs `v0_super_moe` on `data/indian_coal_augmented.csv` ($N=8,423$) | **CRITICAL DATA AUDIT FINDING:** Rows `0..5150` of `indian_coal_augmented.csv` are exact copies of `processed_coal.csv` (the training data!). Rows `5151..8422` ($N=3,272$) are **synthetic linear draws** matching the CIMFR empirical equation (`GCV - CIMFR_formula`: mean `-0.34 kcal/kg`, std `43.84 kcal/kg`, correlation `0.9986`), **not** real Indian laboratory coal assays. |
| `scripts/train_indian_models.py` | Trains 10 models (CPU/CUDA) on `indian_coal_augmented.csv` (`models/indian_gcv_model.joblib`) | Uses a random `80/20` split across duplicated `processed_coal.csv` + synthetic CIMFR draws, inflating test $R^2$ to `0.9952` (`RMSE = 126.75 kcal/kg`) via synthetic formula memorization rather than real Gondwana coal validation. |
| `server.py` | FastAPI production inference & static HTML backend | **CRITICAL ENGINEERING GAPS:** `compute_local_metrics()` returns synthetic trigonometric formulas (`98.0 + mean_dist*18.0 + sin(ash_val*0.5)*4.5`). `shap_features` uses fixed linear heuristics (`65.04`, `45.45`, `76.69`, `33.81`) rather than true TreeSHAP values. No reporting-basis converter, no coalfield/region handling, and no official CIL Grade (`G1–G17`) classifier output. |

---

## 2. Reproducible Baseline v0 Benchmark (CPU Inference Audit)

Evaluated existing saved production artifacts (`models/ensemble_gcv.joblib` and `models/super_moe_pipeline.joblib`) strictly as-is on CPU across four partitions, reporting both `kcal/kg` and `MJ/kg` (`1 MJ/kg = 238.846 kcal/kg`) plus Coal India Limited (CIL) Grade (`G1–G17`) boundary accuracy:

| Evaluation Partition | Model | N | RMSE (kcal/kg) | RMSE (MJ/kg) | MAE (kcal/kg) | MAE (MJ/kg) | MAPE (%) | $R^2$ | CIL G1–G17 Acc (%) |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `processed_coal.csv` *(in-sample full-fit)* | `v0_ensemble_gcv` | 5,151 | 138.96 | 0.582 | 98.50 | 0.412 | 1.49% | 0.9655 | 78.47% |
| `processed_coal.csv` *(in-sample full-fit)* | `v0_super_moe` | 5,151 | 155.94 | 0.653 | 105.92 | 0.443 | 1.65% | 0.9566 | 77.58% |
| `indian_coal_augmented.csv` *(all rows)* | `v0_ensemble_gcv` | 8,423 | 1,286.54 | 5.386 | 765.63 | 3.206 | 24.87% | 0.4930 | 48.77% |
| `indian_coal_augmented.csv` *(all rows)* | `v0_super_moe` | 8,423 | 1,229.79 | 5.149 | 770.61 | 3.226 | 24.39% | 0.5367 | 47.61% |
| `indian_coal_augmented.csv[5151:]` *(synthetic high-ash only)* | `v0_ensemble_gcv` | 3,272 | 2,056.82 | 8.611 | 1,815.86 | 7.603 | 61.69% | -4.9621 | 2.02% |
| `indian_coal_augmented.csv[5151:]` *(synthetic high-ash only)* | `v0_super_moe` | 3,272 | 1,963.41 | 8.220 | 1,817.01 | 7.607 | 60.19% | -4.4329 | 0.43% |
| **Unseen Real USGS High-Ash (`Ash > 27.26%`)** | `v0_ensemble_gcv` | 310 | 1,220.07 | 5.108 | 926.08 | 3.877 | 24.58% | -0.9944 | 17.42% |
| **Unseen Real USGS High-Ash (`Ash > 27.26%`)** | `v0_super_moe` | 310 | **1,107.98** | **4.639** | **894.16** | **3.744** | **23.30%** | **-0.6448** | **12.90%** |

**Core Diagnostic Conclusion:** Because `v0` truncated every training coal above `27.26%` Ash, its tree splits completely collapse (`R^2 = -0.6448`, `RMSE = 1,108 kcal/kg`, CIL Grade Accuracy `12.90%`) on real unseen coals with `27–55%` Ash—the exact regime covering almost all Indian thermal and washery-grade coals from Jharia, Raniganj, Talcher, Korba, and Singrauli.

---

## 3. Literature & Proven Proximate-Only SOTA Methods

### 3.1 Geochemical Feature Embedding Network (GFEN) + XGBoost (2026)
- **Study:** Devendra Kumar Sakhare et al., *"Proximate analysis-based prediction of gross calorific value of Indian coals using a Geochemical Feature Embedding Network (GFEN) and XGBoost regressor"*, *International Journal of Coal Preparation and Utilization* (2026).
- **Method:** Takes only `Ash %`, `Moisture %`, `Volatile Matter %`, and `Fixed Carbon %` plus a domain-informed quality regime feature ("Serial" ash-linked indicator). A neural embedding block learns dense non-linear geochemical latent features, which are passed alongside engineered terms into an XGBoost regressor. Reported $R^2 = 0.9753–0.9881$ across Central and Southern Indian coalfields ($N=219$ and $N=331$).
- **Design Transfer to Our v2 System:** Implement a PyTorch CUDA `GFENEncoder` (residual MLP + gated feature interactions + Huber & monotonicity penalty) whose extracted penultimate geochemical embeddings concatenate with our compositional/physics features to feed GPU `XGBoost`/`CatBoost`.

### 3.2 CSIR-CIMFR (Dhanbad) & Classical Indian Proximate Correlations
- **Majumder, Jain, Banerjee & Barnwal (2008)** (*Fuel*, 87, pp. 3077–3081; CSIR/SECL, $N=250$ Indian coals):
  $$\text{GCV (MJ/kg)} = -0.03 A - 0.11 M + 0.33 VM + 0.35 FC$$
  Converted to $\text{kcal/kg}$ ($\times 238.846$): physically validates negative slopes on $A, M$ and positive slopes on $VM, FC$. Acts as a rock-solid linear physics baseline for residual learning (`ΔGCV = GCV_actual - GCV_Majumder`).
- **Mazumdar (1954) vs. Kumari, Singh, Wood & Hazra (2019)** (*J. Geol. Soc. India*, 93(4), pp. 437–442; CSIR-CIMFR Digwadih, Dhanbad, $N=756$ samples from Jharia, Raniganj, and Mohar/Singrauli):
  - B.K. Mazumdar (1954) modeled GCV linearly in $M$ and $A$ for older low-ash underground coals ($\le 25–30\%$ Ash), failing systematically on modern high-ash open-cast Indian coals ($>35–45\%$ Ash).
  - Kumari et al. (2019) introduced **non-unitary power/interaction exponents** ($M^c, A^e, M^g A^h$) optimized on Jharia/Raniganj/Singrauli datasets, capturing the curved high-ash mineral endothermic penalty (Parr clay/carbonate water-of-hydration heat absorption).
- **CIMFR / CSIR India Proximate Correlation & CIL UHV:**
  - $\text{GCV}_{\text{CIMFR}} = 7787.75 - 197.44 M - 77.986 A + 12.45 FC$
  - Legacy UHV $= 8900 - 138(A + M)$ (overestimates high-volatile coals).
  - Official **Coal India Limited (CIL) Non-Coking Grading (`G1`–`G17`)**: `300 kcal/kg` step bands from `G1 (>7000 kcal/kg)` down to `G17 (2201–2500 kcal/kg)`. Coking coals (prominent in **BCCL / Jharia**) classify via ash brackets: `Steel-I (≤15%)`, `Steel-II (15–18%)`, `Washery-I (18–21%)`, `Washery-II (21–24%)`, `Washery-III (24–28%)`, `Washery-IV (28–35%)`.

### 3.3 Jharia & Raniganj ML Studies & Auxiliary Multi-Task Distillation
- **Regional ML Benchmarks (Jharia / Raniganj):** Comparative studies consistently rank **XGBoost / CatBoost / GBDTs** and **Cubist / SVR-RBF / GPR** well above MLR and empirical correlations on heterogeneous Gondwana basins because drift-origin macerals (inertinite-rich) break fixed linear coefficients. **Gaussian Process Regression (GPR)** and **Conformal Prediction** supply calibration bounds needed to prevent "grade slippage" disputes.
- **Two-Stage / Multi-Task Auxiliary Distillation:** Coal literature combining proximate and ultimate data demonstrates that training a shared neural trunk to jointly predict **GCV + latent elemental proxies (`C`, `H`, `O`, `S`)** during training forces the representation to respect elemental stoichiometry—while dropping the auxiliary elemental heads at inference keeps inference **100% Proximate-Only**! Our raw USGS `CQ20261065053.CSV` already contains **6,684 rows with complete `Carbon`, `Hydrogen`, and `Oxygen` assays**, enabling true multi-task auxiliary distillation on historical data!

### 3.4 Non-Proximate Literature Roadmap (Awareness Only — Not Required at Inference)
1. **LIBS (Laser-Induced Breakdown Spectroscopy) + SVR/RF:**
   - *Pros:* Millisecond real-time conveyor sensing; captures both organic carbon lines and inorganic mineral elements (`Si, Al, Fe, Ca`). Achieves $R^2 > 0.98$ on homogenized pellets.
   - *Cons:* Severe matrix effects, plasma self-absorption, micro-spot sampling heterogeneity across raw coal lumps, high laser/spectrometer CAPEX.
2. **NIR (Near-Infrared) + XRF Fusion Spectroscopy:**
   - *Pros:* Non-contact; NIR captures `C-H / O-H` organic rank bonds while XRF tracks ash mineralogy.
   - *Cons:* Shallow surface penetration, extreme sensitivity to surface moisture/dust and ambient plant humidity, poor cross-basin calibration transfer without adaptation.
3. **Geophysical Well Logs (Density, Neutron, Gamma, Sonic) + ANN/GBDT:**
   - *Pros:* Continuous *in-situ* seam depth profiling during exploration without coring.
   - *Cons:* Indirect rock-physics measurements smoothed over thin shale partings; requires extensive core-lab calibration per coalfield.

---

## 4. Open-Source GitHub & Public Dataset Reconnaissance

### 4.1 GitHub Repositories Identified
1. **`heyuli301` — Cubist & PSO-ANN Coal GCV Repository (`coal_all.csv`)**:
   - Benchmarks 7 regressors across SET1 (Proximate only: `Moisture, VM, Ash -> GCV`), SET2 (Ultimate only), and SET3 (Combined). Uses **Cubist piecewise linear regression rules** + **PSO-optimized MLP**, demonstrating that piecewise linear equations conditioned on coal rank/ash regimes beat global polynomials.
2. **`yuoyuchao/coal-calorific-value-prediction-codes`**:
   - Proximate/elemental CV prediction workflows incorporating Mean Impact Value (MIV) sensitivity auditing and SVR/RF/ANN comparisons.
3. **`usefulbbs/MTL_Unet_PAofCoal`**:
   - Multi-task neural coal analysis incorporating **SPXY (Sample set Partitioning based on joint X–Y distance)** splitting strategies—motivating our stratified + group-aware train/test partitioning so high-ash/high-rank extremes are properly represented without leakage.

### 4.2 High-Value Public Data Targets for Phase 2 Harvesting
1. **USGS Open-File Report 2010-1196 — World Coal Quality Inventory (WoCQI v1)** (`https://pubs.usgs.gov/of/2010/1196/`): Contains real global AND **Indian Gondwana** laboratory assays with exact basis & location tags.
2. **BCCL Official Grade Notification Books & Coking Seam Quality PDFs (`bcclweb.in`)**: Official Dhanbad/Jharia mine- and seam-wise quality/GCV/ash tables (`FY 2013-14` through `FY 2026-27` + coking seam comprehensive test reports).
3. **CIL Subsidiaries (CMPDI / CCL / ECL / SECL / MCL / NCL / SCCL) & MoEFCC PARIVESH Public Mining Plans / EIA Tables**: Seam-wise proximate analysis (`M%, Ash%, VM%, FC%`) paired with `GCV (kcal/kg)` and reporting basis (`Equilibrated 40°C/60% RH` vs `Air-Dried`).
4. **Open-Access Academic Coal Tables (MDPI / PMC / ResearchGate / Springer Open / GitHub `coal_all.csv`)**: Published proximate + GCV datasets for **Jharia**, **Raniganj**, **Singrauli**, **Talcher**, **Korba**, **Bokaro**, and **Karanpura** basins.
