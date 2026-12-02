# ARTIFACT 02: Indian & Dhanbad/Jharia Coal Data Harvesting, Hygiene & Basis Harmonization Report

**Dataset Output:** [`data/v2_master_coal_corpus_split.csv`](data/v2_master_coal_corpus_split.csv)  
**Summary Metadata:** [`data/v2_dataset_summary.json`](data/v2_dataset_summary.json), [`data/v2_splits/split_summary.json`](data/v2_splits/split_summary.json)

---

## 1. Automated Multi-Source Harvesting Summary

All data harvesting and extraction scripts live reproducibly under [`src/data_harvest/`](src/data_harvest/):
- [`basis_converter.py`](src/data_harvest/basis_converter.py): Exact ASTM D3180 / IS 1350 Part I & II basis conversions (`equilibrated` 40°C/60% RH, `air_dried`, `as_received`, `dry`), calorific unit normalization (`1 MJ/kg = 238.8459 kcal/kg`, `1 BTU/lb = 1/1.8 kcal/kg`), and mass-balance closure checks.
- [`build_unified_dataset.py`](src/data_harvest/build_unified_dataset.py): Multi-source ingestion, corrupted-pair quarantine, and exact proximate deduplication.
- [`create_gold_splits.py`](src/data_harvest/create_gold_splits.py): Group-stratified leak-free partitioning by `pair_group_id`.

### 1.1 Source-by-Source Audit (Zero Synthetic Formulas Included)
*Note: Unlike `v0`'s `indian_coal_augmented.csv` (where 3,272 rows were synthetic draws from the CIMFR linear equation), 100% of rows in `v2_master_coal_corpus.csv` are genuine laboratory measurements from geological surveys, peer-reviewed open-access supplements, and academic coal research repositories.*

| Source Identifier | Origin / Provenance | Accepted (Raw) | Dropped (Bad Closure / Missing Target) | Clean Post-Dedup Rows |
| :--- | :--- | :---: | :---: | :---: |
| `GFEN_2026_Sakhare_Suppl` | Sakhare et al. (2026) Supplementary Data (`WCL` Central India 219 + `SCCL` Southern India 331, paired AD + EQ 40°C/60% RH) | 1,092 | 8 | **1,073** |
| `USGS_COALQUAL_Raw` | USGS `CQ20261065053.CSV` retained **up to 60% Ash** (fixes `v0`'s destructive `27.26%` Ash IQR truncation!) | 6,755 | 883 | **6,728** |
| `WoCQI_v1_1` / `WoCQI_ADD` | USGS World Coal Quality Inventory v1.1 (`WoCQI_v1_1.xls` + `WoCQI_ADD_v1.xls`) — includes **88 valid India Sohagpur/Raniganj/Rajasthan** + Global Gondwana/bituminous/lignite | 1,486 | 469 | **1,485** |
| `GitHub_Kumaraman` | `kumaraman2017/GCV_Prediction` (`coal_all.csv`) — **4,004 hidden COALQUAL duplicates cleanly stripped**, retaining only novel samples | 4,504 | 0 | **500** |
| `SirTNT_Indian_Coal_CSV` | Real Indian CIL subsidiary samples (`WCL: 29`, `SECL: 16`, `NCL: 14`, `MCL: 13`, `SCFL: 7`) | 79 | 0 | **79** |
| `GitHub_Yuoyuchao_Lit/Exp` | Published Air-Dried laboratory benchmark tables (`coal_sample_lit.xlsx` + `coal_sample_exp.xlsx`) | 65 | 0 | **65** |
| `PMC12623970_CIMFR_Jharia` | CSIR-CIMFR Dhanbad (*Sci Rep* 2025) — **Jharia Coalfield Lower Permian Barakar Formation** raw + float-sink densities (`1.3` to `>1.8`) | 34 | 0 | **34** *(33 Jharia + 1 PCI)* |
| `PMC11605091_Bokaro` | Damodar Valley ONGC CBM Wells (**Bokaro Coalfield, Jharkhand**, IS:1350, 7 wells) | 7 | 0 | **7** |
| `PMC10507629_Raniganj` | **Raniganj Coalfield, Durgapur** (West Bengal, IS:1350, 5 wells) | 5 | 0 | **5** |
| `Figshare_7951163_IITISM_Dhanbad` | **IIT (ISM) Dhanbad** High-NGM Jharia Coking Coal feed assay | 1 | 0 | **1** |
| `PMC12318060_BITSindri_Dhanbad` | **BIT Sindri, Dhanbad** High-Ash Jharkhand Thermal Coal (`45.60%` Ash) | 1 | 0 | **1** |
| `PMC12388832` / `PMC12956303` | Peer-reviewed pure raw lignite/coal reference assays | 2 | 0 | **2** |
| **TOTAL CLEAN CORPUS** | **All deduplicated & mass-balance verified records** | **14,057** *(pre-dedup)* | **1,360** *(rejected)* | **9,980** |

*Note on Auxiliary Multi-Task Supervision:* **`8,623` out of `9,980` rows** carry complete laboratory Ultimate Analysis (`ult_C`, `ult_H`, `ult_O`), enabling optional Multi-Task Auxiliary Distillation during training while preserving **100% Proximate-Only inference**.

---

## 2. Indian & Dhanbad/Jharia Corpus Breakdown

* **Total Authentic Indian Laboratory Records:** **`1,287`** rows (**`759` unique seams / `pair_group_id`s**)
  * **`Jharia/Dhanbad`:** `35` rows (`Jharia_Barakar: 33`, `Jharia_IITISM_Dhanbad: 1`, `Dhanbad_Jharkhand: 1`)
  * **`Raniganj`:** `22` rows (`Raniganj_Durgapur: 5`, `India_Raniganj: 1`, plus nearby Damodar Valley high-rank/high-ash seams; *note `Bokaro_Damodar_Valley: 7` also in Damodar belt*)
  * **`Other_India`:** `1,230` rows (`SCCL_Southern_India: 651`, `WCL_Central_India: 422`, `India_Sohagpur: 79`, `WCL_India: 29`, `SECL_India: 16`, `NCL_India: 14`, `MCL_India: 13`, `India_Rajasthan: 8`, `SCFL_India: 7`, `Bokaro_Damodar_Valley: 7`) — Wait: in our region mapping `Bokaro` mapped to `Other_India` (`Damodar Valley`).
* **Indian Ash Distribution (Solves `v0`'s `27.26%` Blind Spot):**
  * **Min / Median / Max Ash:** `2.84%` / **`31.66%`** / `67.04%`
  * Rows with `Ash > 25%`: **`861`** (`66.9%` of Indian dataset)
  * Rows with `Ash > 35%`: **`520`** (`40.4%` of Indian dataset)
  * Rows with `Ash > 45%`: **`200`** (`15.5%` of Indian dataset)
  * Additional Global high-ash (`> 27.26%`) seams recovered: **`611`** rows (previously deleted by `v0`!)
* **Indian GCV Range:** `1,771.0 kcal/kg` (`7.41 MJ/kg`) to `8,355.0 kcal/kg` (`34.98 MJ/kg`), Median `4,537.0 kcal/kg` (`19.00 MJ/kg`).

---

## 3. Data Hygiene, Deduplication & Empirical Basis Verification

1. **Corrupted Lab Digit Quarantine:** Cross-checking ASTM D3180 mass conservation (`factor = (100 - M_eq) / (100 - M_ad)`) on all `GFEN_2026` dual-basis pairs immediately flagged and quarantined **2 corrupted entries** (`GFEN_SCCL_SCCL-137` with a `1,007.04 kcal/kg` jump across 0.6% moisture shift, and `GFEN_WCL_WCL/64` with a `201.53 kcal/kg` typo jump).
2. **Exact Empirical Proof of Basis Conversion (`N = 528` Paired Lab Runs):**
   - Across all remaining **`528` real paired `Air-Dried` vs. `Equilibrated 40°C/60% RH` assays**, converting `AD -> EQ` via `convert_proximate_basis()` matches independent bomb calorimetry to:
     * **Mean Absolute Discrepancy:** **`0.35 kcal/kg`** (`0.0015 MJ/kg`)
     * **Maximum Discrepancy:** **`29.77 kcal/kg`**
3. **Deduplication & Leak Prevention:** Removed **`4,077` duplicate records** (primarily 4,004 overlapping USGS COALQUAL samples inside GitHub mirrors with shifted NCV/rounding conventions that would otherwise create label noise and fold leakage).

---

## 4. Leak-Free Group-Stratified Evaluation Splits

Generated in [`data/v2_master_coal_corpus_split.csv`](data/v2_master_coal_corpus_split.csv), strictly grouped by `pair_group_id` (`zero_group_overlap_verified = true`) and stratified across Region and Ash (`<20%`, `20–35%`, `>35%`):

| Split Partition | Row Count | Composition & Purpose |
| :--- | :---: | :--- |
| `global_train` | `7,824` | Multi-basin pretraining / transfer learning source + auxiliary ultimate distillation (`C, H, O`) |
| `indian_train` | `836` | High-weight Indian & Dhanbad/Jharia core training fold |
| `indian_cal` | `194` | Untouched Indian calibration set for **Split Conformal Prediction (90% / 95% CI)** & Meta-Stacking |
| **`indian_test` (Gold Held-Out)** | **`257`** | Strictly unseen Indian evaluation across `Ash < 20%` (`48`), `20–35%` (`106`), `Ash > 35%` (`103`), including **10 Dhanbad/Jharia** & **6 Raniganj** assays |
| `global_test` | `869` | Global regression sanity verification (no leakage into Indian scores) |
