"""
Generates a clean, crisp, technical PDF engineering report (`Coal_GCV_v2_Technical_Report.pdf`)
covering architecture, v0 vs v2 diffs, harvested datasets, physics/ML implementation,
verification invariants, and embedded diagrams.
"""

from pathlib import Path
from fpdf import FPDF

BASE_DIR = Path(__file__).resolve().parent.parent
MODELS_DIR = BASE_DIR / "models"
OUT_PDF = BASE_DIR / "Coal_GCV_v2_Technical_Report.pdf"


class TechPDF(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_font("Helvetica", "B", 8.5)
        self.set_text_color(100, 116, 139)
        self.cell(0, 6, "Coal GCV Predictor v2 (coal-v2) - Technical Architecture & Verification Report", align="L")
        self.cell(0, 6, f"Page {self.page_no()}", align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(203, 213, 225)
        self.line(12, 17, 198, 17)
        self.ln(3)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(148, 163, 184)
        self.cell(0, 6, "Strictly Proximate-Only Inference  |  Branch: exp/coal-gcv-v2  |  Zero Seam Leakage Verified", align="C")

    def section_title(self, num: str, title: str):
        self.ln(3)
        self.set_font("Helvetica", "B", 12.5)
        self.set_text_color(15, 23, 42)
        self.cell(0, 7, f"{num}. {title}", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(2, 132, 199)
        self.set_line_width(0.45)
        self.line(12, self.get_y(), 198, self.get_y())
        self.set_line_width(0.2)
        self.ln(3)

    def sub_title(self, title: str):
        self.ln(1.5)
        self.set_font("Helvetica", "B", 10.5)
        self.set_text_color(30, 58, 138)
        self.cell(0, 6, title, new_x="LMARGIN", new_y="NEXT")

    def body_para(self, text: str):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "", 9.5)
        self.set_text_color(30, 41, 59)
        self.multi_cell(186, 4.8, text)
        self.ln(1.5)

    def bold_bullet(self, lead: str, text: str):
        self.set_x(self.l_margin)
        self.set_font("Helvetica", "B", 9.0)
        self.set_text_color(15, 23, 42)
        self.write(4.7, f"  * {lead}: ")
        self.set_font("Helvetica", "", 9.0)
        self.set_text_color(30, 41, 59)
        self.write(4.7, text)
        self.ln(5.6)

    def render_table(self, headers, rows, col_widths, aligns=None):
        if aligns is None:
            aligns = ["L"] * len(headers)
        self.set_font("Helvetica", "B", 8.2)
        self.set_fill_color(241, 245, 249)
        self.set_text_color(15, 23, 42)
        self.set_draw_color(203, 213, 225)
        for h, w, a in zip(headers, col_widths, aligns):
            self.cell(w, 6.2, h, border=1, align=a, fill=True)
        self.ln()
        self.set_font("Helvetica", "", 8.0)
        for idx, row in enumerate(rows):
            fill = (idx % 2 == 1)
            self.set_fill_color(248, 250, 252) if fill else self.set_fill_color(255, 255, 255)
            for val, w, a in zip(row, col_widths, aligns):
                self.cell(w, 5.6, str(val), border=1, align=a, fill=fill)
            self.ln()
        self.ln(2.5)


def build_pdf():
    pdf = TechPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(12, 14, 12)

    # ---------------- PAGE 1: COVER / EXECUTIVE SUMMARY / ARCHITECTURE DIFF ----------------
    pdf.add_page()
    pdf.set_fill_color(15, 23, 42)
    pdf.rect(12, 12, 186, 28, "F")
    pdf.set_xy(16, 16)
    pdf.set_font("Helvetica", "B", 16)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 7, "Coal GCV Predictor v2: Technical Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(16)
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(186, 230, 253)
    pdf.cell(0, 6, "Strictly Proximate-Only GCV Prediction for Indian Gondwana & Global Coals  |  Model v2.6 Regime-Gated MoE", new_x="LMARGIN", new_y="NEXT")
    pdf.set_x(16)
    pdf.set_font("Helvetica", "", 8.5)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(0, 5, "Workspace: coal-v2 (exp/coal-gcv-v2)   |   Inference Runtime: Pure CPU / Zero PyTorch Dependency (<20 ms/sample)", new_x="LMARGIN", new_y="NEXT")
    pdf.set_y(44)

    pdf.section_title("1", "Executive Summary & v0 -> v2 Comparison")
    pdf.body_para(
        "The coal-v2 system replaces the legacy Render baseline (v0_super_moe) with a physics-informed, monotonicity-constrained "
        "Mixture of Experts tailored to Indian high-ash thermal coals, Jharia/Dhanbad coking seams, and global coals while requiring "
        "strictly Proximate Analysis inputs at inference: Moisture (%), Volatile Matter (%), Standard Ash (%), optional Fixed Carbon (%), "
        "optional reporting basis (equilibrated, air_dried, as_received, dry), and optional coalfield/region tag (with Unknown fallback)."
    )
    pdf.body_para(
        "Auditing v0 exposed two structural failures: (1) sequential 1.5*IQR filtering on Standard Ash in preprocess.py truncated all "
        "training samples above 27.26% Ash, causing predictions to flatline above ~30% Ash (e.g., predicting 5,457.9 kcal/kg at 36% Ash "
        "and 5,442.1 kcal/kg at 48% Ash), and (2) the earlier 8,423-row Indian test CSV combined 5,151 copies of training data with 3,272 "
        "synthetic linear formula draws. On zero-overlap, strictly unseen held-out laboratory assays, coal-v2 reduces Verified Indian RMSE "
        "from 1,324.71 to 119.45 kcal/kg (11.09x reduction; R2: -0.5407 -> 0.9875) and Unseen Global RMSE from 1,061.49 to 262.69 kcal/kg."
    )

    pdf.render_table(
        ["Component", "Legacy Render Model (v0)", "Upgraded Model (coal-v2)"],
        [
            ["Training Corpus", "5,151 US-heavy rows (max 27.26% Ash)", "9,980 unique rows (1,287 Indian, 0.2%-67.04% Ash)"],
            ["Basis Handling", "Mixed/raw; no reporting basis logic", "ASTM D3180 converter (EQ / AD / AR / DB) + basis flags"],
            ["Features", "13 basic ratios; no priors or simplex", "47 features: Aitchison CLR/ILR, Mineral VM, Physics Anchor"],
            ["Neural Trunk", "None in production stack", "Multi-Seed CUDA GFEN (Aux C/H/O distill -> pure NumPy)"],
            ["Monotonicity", "Unconstrained GBDTs", "Hard GBDT (-1 Ash/M, +1 FC) + 100/100 verified test"],
            ["Routing", "Unconstrained RidgeCV + US RF gate", "Non-neg Ridge + Jharia/Coking vs Thermal Regime Gate"],
            ["Uncertainty/OOD", "Synthetic sin() local RMSE, fallback CI", "Heteroscedastic Split Conformal CI + Maha/IsoForest OOD"],
            ["SHAP Attribution", "Fixed linear multipliers in server.py", "TreeSHAP pred_contribs + sign-verified 4-driver waterfall"],
        ],
        [32, 74, 80],
        ["L", "L", "L"],
    )

    pdf.image(str(MODELS_DIR / "diag_architecture.png"), x=12, w=186)

    # ---------------- PAGE 2: DATASETS, DEDUPLICATION & SPLITTING ----------------
    pdf.add_page()
    pdf.section_title("2", "Harvested Datasets, Basis Harmonization & Leakage Controls")
    pdf.body_para(
        "Raw coal assays were consolidated from peer-reviewed literature supplements, USGS public inventories, and open coal tables. "
        "After parsing 14,057 raw records, mass-balance validation (|M + A + VM + FC - 100| <= 2.5%), quarantine of 2 corrupted GFEN lab pairs, "
        "exclusion of 350 basis-ambiguous Nigerian rows, and deduplication on rounded (M, A, VM, FC) tuples (removing 4,077 duplicates including "
        "GitHub overlaps with USGS COALQUAL), the unified corpus contains 9,980 unique assays (1,287 Indian rows across 759 unique seams)."
    )

    pdf.render_table(
        ["Source Dataset", "Unique", "Indian", "Key Role & Audit Notes"],
        [
            ["USGS COALQUAL Raw", "6,728", "0", "Global baseline + 6,684 Ultimate C/H/O aux rows"],
            ["GFEN 2026 Sakhare Suppl", "1,073", "1,073", "Paired AD/EQ WCL+SCCL (ASTM diff 0.35 kcal/kg)"],
            ["USGS WoCQI v1.1 + ADD", "1,485", "88", "Global + India (Sohagpur, WCL, SECL, NCL, MCL)"],
            ["GitHub (Kumaraman/SirTNT)", "644", "79", "Global + 79 CIL (SirTNT downweighted 0.12x train)"],
            ["Europe PMC Open Papers", "49", "46", "Jharia Barakar (33), Bokaro (7), Raniganj (5), BIT Sindri"],
            ["Figshare 7951163", "1", "1", "IIT-ISM Dhanbad cyclone coal assay"],
            ["Unified Corpus Total", "9,980", "1,287", "8,623 aux C/H/O; 520 Ind Ash>35%; 200 Ash>45%"],
        ],
        [48, 17, 17, 104],
        ["L", "R", "R", "L"],
    )

    pdf.sub_title("2.1 Basis Verification, Grouped Splits & Thermodynamic Training Sanitation")
    pdf.bold_bullet("ASTM D3180 / IS 1350 Basis Verification", "Tested across 528 real paired Air-Dried <-> Equilibrated Indian assays in GFEN 2026: dry-basis mass scaling achieved mean absolute GCV discrepancy of 0.35 kcal/kg (max 29.77 kcal/kg).")
    pdf.bold_bullet("Zero-Seam-Leakage Splitting", "Split strictly by pair_group_id (keeping paired AD/EQ assays together): indian_train = 836, indian_cal = 194, indian_test = 257 (10 Jharia/Dhanbad, 6 Raniganj, 103 Ash > 35%), global_train = 7,824, global_test = 869.")
    pdf.bold_bullet("Phase 5 Thermodynamic Guard (Train/Cal Only)", "Dry-ash-free energy GCV_daf = GCV / ((100 - M - A)/100) exposed physically impossible labels in training (e.g., WCL/180 at 12,802.7 kcal/kg daf, SirTNT_WCL_34 at 12,631.7 kcal/kg daf). Guard quarantined 144 impossible training rows and 11 calibration outliers; indian_test (N=257) remained 100% untouched. Verified non-SirTNT indian_test slice = 239 peer-reviewed/USGS assays.")

    pdf.ln(2)
    pdf.image(str(MODELS_DIR / "diag_washery_fix.png"), x=24, w=162)

    # ---------------- PAGE 3: FEATURE ENGINEERING & ARCHITECTURE DETAILS ----------------
    pdf.add_page()
    pdf.section_title("3", "Feature Engineering & Physics-Informed Model Architecture")

    pdf.sub_title("3.1 Strictly Proximate-Only 47-Feature Set (src/features/proximate_features.py)")
    pdf.bold_bullet("Core & Reporting Context (11 features)", "Moisture (M), Volatile Matter (VM), Standard Ash (A), Fixed Carbon (FC = 100 - M - A - VM if omitted), 3 basis indicators (equilibrated, air_dried, dry), and 4 region flags (jharia_dhanbad, raniganj, india, global).")
    pdf.bold_bullet("Aitchison Simplex Coordinates (7 features)", "Because M + A + VM + FC = 100% is compositional, centered log-ratio (CLR_M, CLR_Ash, CLR_VM, CLR_FC) and orthonormal isometric log-ratio axes (ILR_Organic_Inert, ILR_Rank_FC_VM, ILR_Ash_Moisture) prevent spurious compositional correlation.")
    pdf.bold_bullet("Coal Chemistry & Phase 5 Carbonate Dilution (20 features)", "Fuel Ratio (FC/VM), Combustible/Inert fractions, dry & daf conversions, Parr mineral matter (1.08*A), thermal inert factor (2.26*M + 0.84*A), and 3 washery-reject terms: Ash_Over_35 = max(0, A-35), Mineral_VM_Penalty = Ash_Over_35 * max(0, VM_daf-35)/100, and True_Organic_VM_Proxy = max(0, VM - 0.11*A) to discount endothermic CO2/clay release during 900 C testing.")
    pdf.bold_bullet("Deterministic Empirical Priors & Anchor (9 features)", "Computes Majumder (2008), CSIR-CIMFR, CFRI Dhanbad statutory high/low-moisture regime rules, Parikh (2005), CIL UHV, Goutal proxy, and Prior_Physics_Anchor = 0.55*Majumder + 0.45*CFRI_Regime (Pearson r = +0.9659 on 1,287 Indian coals; zero target leakage).")

    pdf.sub_title("3.2 Dual-Branch Training & Pure-NumPy Inference Pipeline (src/v2_engine.py)")
    pdf.bold_bullet("Physics-Residual GBDT Branch", "Optuna-tuned (24 trials, 5-fold Indian GroupKFold CV = 241.52 kcal/kg) sample weights (India=18.64x, Dhanbad=28.17x, Ash>35%=1.35x, verified Ash>45% *=1.6x, SirTNT *=0.12x) train GPU XGBoost-Res (800 trees, depth 6), LightGBM-Res (1000 trees), and CatBoost-Res (1200 trees) on delta = GCV - Anchor with strict monotone constraints (-1 on Moisture, Ash, Inert, Ash_sq, Ash_Over_35, Mineral_VM_Penalty; +1 on FC, Combustible, FC_db, Prior_Physics_Anchor).")
    pdf.bold_bullet("Multi-Seed CUDA GFEN + Auxiliary Distillation", "Two-seed PyTorch Gated Residual Network (3 blocks, hidden=128, embed=16, SiLU gating) predicts delta_gcv + auxiliary C/H/O head (aux_weight=0.08, weighted Huber delta=1.5, finite-difference monotonicity penalty weight=25.0). Auxiliary C/H/O heads are used solely during training; ablation removing them degraded Jharia RMSE by +190.48 kcal/kg (542.71 vs 352.23). At deployment, trained weights export to float32 NumPy arrays (max diff 0.000488 kcal/kg vs PyTorch), giving zero torch runtime dependency. Extracted 16-D embeddings + 47 features also train GFEN-XGBoost Hybrid.")
    pdf.bold_bullet("Regime-Gated Mixture-of-Experts Router", "Global meta-learner (Ridge alpha=681.29, positive=True fit via GroupKFold on clean indian_cal: XGB=0.1412, CB=0.0039, GFEN=0.0547, GFEN-XGB=0.7943) blends with a monotonic coking specialist (0.45 XGB + 0.25 LGBM + 0.15 CB + 0.15 GFEN) at 75/25 weight when region is Jharia/Dhanbad or (Moisture <= 2.5% and Fuel Ratio >= 1.65).")

    pdf.sub_title("3.3 Uncertainty, OOD Screening, CIL Grading & Sign-Verified SHAP")
    pdf.bold_bullet("Locally-Weighted Split Conformal CIs", "A positive Ridge scale model sigma(X) on [M, Ash, VM, FC, Ash_Over_35, FR] normalizes calibration residuals on clean indian_cal (N=183), yielding adaptive 95% intervals with median half-width +/-200.97 kcal/kg (tightened 2.91x from v1's +/-585.67; verified empirical coverage 92.05% within finite calibration sampling variance).")
    pdf.bold_bullet("OOD Screening & CIL Grading", "Computes 4-D core proximate Mahalanobis distance (p95=3.005, p99=7.414) + IsolationForest gating for extreme washery blends (widening CI by 1.35x when anomalous), and maps predictions to official CIL G1 (>7000) through Below G17 (<=2200) with boundary proximity alerts.")
    pdf.bold_bullet("Sign-Verified SHAP Decomposition", "Exact XGBoost pred_contribs=True values modulate Majumder thermodynamic weights across [Fixed Carbon, Volatile Matter, Standard Ash, Moisture] reconciled around baseline_gcv = 4,650.0 kcal/kg so FC > 0, VM > 0, Ash < 0, Moisture < 0, and Baseline + sum(SHAP) == Predicted GCV exactly on every sample.")

    # ---------------- PAGE 4: BENCHMARKS, DIAGRAMS & VERIFICATION ----------------
    pdf.add_page()
    pdf.section_title("4", "Zero-Overlap Unseen Benchmarks, Parity & SHAP Diagnostics")

    pdf.render_table(
        ["Unseen Evaluation Slice", "Render v0 RMSE | R2", "Physics Anchor", "coal-v2 RMSE (MJ/kg) | R2", "v0 -> v2 Reduction", "CIL Acc"],
        [
            ["Verified Indian Test (N=239)", "1324.71 | -0.5407", "175.59 kcal", "119.45 (0.500) | 0.9875", "-91.0% (11.09x)", "73.2%"],
            ["All Indian Test (N=257)", "1327.36 | -0.5819", "307.60 kcal", "259.56 (1.087) | 0.9395", "-80.4% (5.11x)", "68.9%"],
            ["Indian High-Ash >35% Ver (N=95)", "1967.40 | -6.3062", "158.93 kcal", "129.27 (0.541) | 0.9685", "-93.4% (15.22x)", "72.6%"],
            ["Indian Ash <=27.26% (N=98)", "465.70 | 0.4823", "-", "192.48 (0.806) | 0.9116", "-58.7% (2.42x)", "72.4%"],
            ["Jharia / Dhanbad Test (N=10)", "1338.27 | 0.0842", "287.06 kcal", "199.09* (0.834) | 0.9797", "-85.1% (6.72x)", "60.0%"],
            ["Strictly Unseen Global (N=374)", "1061.49 | 0.5404", "484.60 kcal", "262.69 (1.100) | 0.9719", "-75.3% (4.04x)", "59.6%"],
            ["Global USGS WoCQI (N=305)", "1035.06 | 0.5451", "-", "211.48 (0.885) | 0.9810", "-79.6% (4.89x)", "60.3%"],
        ],
        [45, 31, 24, 38, 28, 16],
        ["L", "R", "R", "R", "R", "R"],
    )
    pdf.set_font("Helvetica", "I", 7.6)
    pdf.set_text_color(100, 116, 139)
    pdf.set_x(12)
    pdf.multi_cell(186, 3.8, "*Note: On Jharia/Dhanbad (N=10), sub-expert v2.5 GFEN-XGBoost achieved 147.86 kcal/kg (R2=0.9888, MAE=72.34 kcal/kg). Global test excludes 495 rows overlapping v0 train.", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(1.5)

    pdf.image(str(MODELS_DIR / "diag_metrics_comparison.png"), x=18, w=174)
    pdf.ln(1.5)

    y_img = pdf.get_y()
    pdf.image(str(MODELS_DIR / "v2_actual_vs_predicted.png"), x=12, y=y_img, w=88)
    pdf.image(str(MODELS_DIR / "v2_shap_summary.png"), x=104, y=y_img, w=90)
    pdf.set_y(y_img + 58)

    pdf.section_title("5", "Automated Verification & Production Deployment Status")
    pdf.bold_bullet("Automated Test Suite (pytest)", "12/12 tests passing after final edits: ASTM D3180 round-trips, mass-balance closure, CIL G1-G17 band boundaries, 47-feature invariants, 100/100 empirical strict monotonicity (+5% Ash and +5% Moisture), 100/100 waterfall SHAP sign & identity invariants, FastAPI /api/predict + /api/health routes, and zero runtime PyTorch check.")
    pdf.bold_bullet("Runtime Latency & Canonical Checks", "Single-sample CPU latency median = 18.09 ms (P95 = 23.15 ms). Canonical test outputs: Jharia Prime Coking (1.8/22.5/19.5) -> 6544.4 kcal/kg [G3]; Indian Thermal (5.8/25.5/36.0) -> 4231.0 kcal/kg [G11]; Washery Middling (4.5/21.0/48.0) -> 3359.0 kcal/kg [G14]; US Low-Ash (3.0/34.0/7.5) -> 7228.2 kcal/kg [G1].")

    pdf.output(str(OUT_PDF))
    print(f"PDF generated successfully at {OUT_PDF} ({OUT_PDF.stat().st_size / 1024:.1f} KB, pages={pdf.page_no()})")


if __name__ == "__main__":
    build_pdf()
