"""
Strictly Proximate-Only Geochemical, Compositional (Aitchison), and Physics-Prior Feature Engineering.

Inputs strictly limited to:
  - Moisture (%)
  - Volatile Matter (%)
  - Standard Ash (%)
  - Fixed Carbon (%) [auto-computed as 100 - (M + A + VM) if omitted]
  - Optional reporting basis ('equilibrated', 'air_dried', 'as_received', 'dry')
  - Optional region ('Jharia/Dhanbad', 'Raniganj', 'Other_India', 'Global', 'Unknown')
"""

from typing import List, Optional, Tuple
import numpy as np
import pandas as pd

from src.data_harvest.basis_converter import KCAL_PER_MJ, normalize_basis_label

BASIS_CATEGORIES = ("equilibrated", "air_dried", "as_received", "dry")
REGION_CATEGORIES = ("Jharia/Dhanbad", "Raniganj", "Other_India", "Global", "Unknown")


def normalize_region_tag(region: Optional[str]) -> str:
    """Maps raw basin / coalfield strings onto canonical hierarchical region tags."""
    if not region or str(region).strip().lower() in ("", "nan", "none", "unknown"):
        return "Unknown"
    r = str(region).strip().lower()
    if any(k in r for k in ("jharia", "dhanbad", "bccl", "barakar", "moonidih", "sudamdih", "katras", "bastacolla", "patherdih")):
        return "Jharia/Dhanbad"
    if any(k in r for k in ("raniganj", "ecl", "durgapur", "asansol", "sonepur")):
        return "Raniganj"
    if any(k in r for k in ("india", "ccl", "secl", "mcl", "ncl", "wcl", "sccl", "scfl", "talcher", "korba", "singrauli", "sohagpur", "bokaro", "karanpura", "godavari", "ib valley", "wardha", "rajasthan", "madhya pradesh", "odisha", "chhattisgarh", "jharkhand", "gondwana", "neveli", "neyveli")):
        return "Other_India"
    return "Global"


def compute_cil_grade(gcv_kcal: float) -> Tuple[str, str, Optional[float]]:
    """
    Maps predicted GCV (kcal/kg) onto official Coal India Limited (CIL) non-coking grades (G1-G17).
    Returns (grade_label, band_description, distance_to_nearest_cutoff_kcal).
    """
    cutoffs = [
        ("G1", 7000.0, None, "> 7,000"),
        ("G2", 6700.0, 7000.0, "6,701 - 7,000"),
        ("G3", 6400.0, 6700.0, "6,401 - 6,700"),
        ("G4", 6100.0, 6400.0, "6,101 - 6,400"),
        ("G5", 5800.0, 6100.0, "5,801 - 6,100"),
        ("G6", 5500.0, 5800.0, "5,501 - 5,800"),
        ("G7", 5200.0, 5500.0, "5,201 - 5,500"),
        ("G8", 4900.0, 5200.0, "4,901 - 5,200"),
        ("G9", 4600.0, 4900.0, "4,601 - 4,900"),
        ("G10", 4300.0, 4600.0, "4,301 - 4,600"),
        ("G11", 4000.0, 4300.0, "4,001 - 4,300"),
        ("G12", 3700.0, 4000.0, "3,701 - 4,000"),
        ("G13", 3400.0, 3700.0, "3,401 - 3,700"),
        ("G14", 3100.0, 3400.0, "3,101 - 3,400"),
        ("G15", 2800.0, 3100.0, "2,801 - 3,100"),
        ("G16", 2500.0, 2800.0, "2,501 - 2,800"),
        ("G17", 2200.0, 2500.0, "2,201 - 2,500"),
    ]
    v = float(gcv_kcal)
    for grade, low, high, desc in cutoffs:
        if v > low and (high is None or v <= high):
            dist_low = abs(v - low)
            dist_high = abs(high - v) if high is not None else float("inf")
            return grade, desc, round(min(dist_low, dist_high), 1)
    return "Below G17", "<= 2,200", round(abs(2200.0 - v), 1)


def build_proximate_features(
    df: pd.DataFrame,
    include_region_basis: bool = True,
) -> pd.DataFrame:
    """
    Computes strictly proximate-only geochemical, Aitchison compositional, and physics-prior features.
    Zero target dependency; invariant to input column aliases.
    """
    m_col = "Moisture" if "Moisture" in df.columns else "moisture"
    a_col = "Standard Ash" if "Standard Ash" in df.columns else ("Ash" if "Ash" in df.columns else "ash")
    vm_col = "Volatile Matter" if "Volatile Matter" in df.columns else ("VM" if "VM" in df.columns else "vm")
    fc_col = "Fixed Carbon" if "Fixed Carbon" in df.columns else ("FC" if "FC" in df.columns else "fc")

    m = pd.to_numeric(df[m_col], errors="coerce").to_numpy(dtype=np.float64)
    ash = pd.to_numeric(df[a_col], errors="coerce").to_numpy(dtype=np.float64)
    vm = pd.to_numeric(df[vm_col], errors="coerce").to_numpy(dtype=np.float64)

    if fc_col in df.columns:
        fc_raw = pd.to_numeric(df[fc_col], errors="coerce").to_numpy(dtype=np.float64)
        fc = np.where(np.isnan(fc_raw), 100.0 - (m + ash + vm), fc_raw)
    else:
        fc = 100.0 - (m + ash + vm)

    fc = np.maximum(fc, 0.05)
    vm_safe = np.maximum(vm, 0.05)
    ash_safe = np.maximum(ash, 0.05)
    m_safe = np.maximum(m, 0.05)

    # ------------------------------------------------------------------
    # 1. Aitchison Compositional Geometry (Simplex M + A + VM + FC = 100)
    # ------------------------------------------------------------------
    comp = np.column_stack([m_safe, ash_safe, vm_safe, fc])
    comp = comp / np.sum(comp, axis=1, keepdims=True)
    log_comp = np.log(comp)
    geom_mean_log = np.mean(log_comp, axis=1, keepdims=True)
    clr = log_comp - geom_mean_log

    # Sequential Binary Partition (Orthonormal ILR coordinates)
    # ILR_1: Organic (FC, VM) vs Inert Ballast (Ash, Moisture)
    ilr_organic_vs_inert = np.log(np.sqrt(comp[:, 3] * comp[:, 2]) / np.sqrt(comp[:, 1] * comp[:, 0]))
    # ILR_2: Solid Char vs Volatiles within Organic (Rank axis)
    ilr_fc_vs_vm = (1.0 / np.sqrt(2.0)) * np.log(comp[:, 3] / comp[:, 2])
    # ILR_3: Mineral Ash vs Moisture within Inert Ballast
    ilr_ash_vs_m = (1.0 / np.sqrt(2.0)) * np.log(comp[:, 1] / comp[:, 0])

    # ------------------------------------------------------------------
    # 2. Coal Chemistry & Combustion Ratios
    # ------------------------------------------------------------------
    combustible = np.maximum(fc + vm, 0.1)
    inert = m + ash
    dry_denom = np.maximum(100.0 - m, 1.0)

    fuel_ratio = fc / vm_safe
    vm_daf = 100.0 * vm / combustible
    fc_daf = 100.0 * fc / combustible
    ash_db = 100.0 * ash / dry_denom
    fc_db = 100.0 * fc / dry_denom
    vm_db = 100.0 * vm / dry_denom

    ash_to_comb = ash / combustible
    comb_to_inert = combustible / np.maximum(inert, 0.1)
    parr_mm = 1.08 * ash
    thermal_inert_factor = (2.26 * m) + (0.84 * ash)

    m_x_ash = m * ash
    ash_sq = ash ** 2
    vm_daf_x_fc = vm_daf * fc
    fc_x_vm = fc * vm
    ash_to_fc = ash / fc

    # Mineral carbonate / kaolinite dehydration penalty in high-ash Indian/washery coals
    ash_over_35 = np.maximum(0.0, ash - 35.0)
    mineral_vm_penalty = ash_over_35 * np.maximum(0.0, vm_daf - 35.0) / 100.0
    true_organic_vm_proxy = np.maximum(0.0, vm - 0.11 * ash)

    # ------------------------------------------------------------------
    # 3. Physics-Informed Empirical Priors (kcal/kg)
    # ------------------------------------------------------------------
    # Majumder et al. (2008) Indian coal correlation (MJ/kg -> kcal/kg)
    prior_majumder_kcal = (-0.03 * ash - 0.11 * m + 0.33 * vm + 0.35 * fc) * KCAL_PER_MJ
    # CSIR-CIMFR Dhanbad general correlation
    prior_cimfr_kcal = 7787.75 - 197.44 * m - 77.986 * ash + 12.45 * fc
    # Official CFRI / BCCL Dhanbad Statutory Proximate Formulas (kcal/kg)
    # High moisture (>2%): (154 * (100 - (M + 1.1*A)) - 108*M) / 1.8
    # Low moisture (<=2%, e.g. Jharia prime coking): (165*FC + 136*(VM - 0.1*A) - 108*M) / 1.8
    prior_cfri_high_moist = (154.0 * (100.0 - (m + 1.1 * ash)) - 108.0 * m) / 1.8
    prior_cfri_low_moist = (165.0 * fc + 136.0 * (vm - 0.1 * ash) - 108.0 * m) / 1.8
    prior_cfri_regime = np.where(m <= 2.0, prior_cfri_low_moist, prior_cfri_high_moist)
    # Parikh, Channiwala & Ghosal (2005, Fuel) universal correlation (MJ/kg -> kcal/kg)
    prior_parikh_kcal = (0.3536 * fc + 0.1559 * vm - 0.0078 * ash) * KCAL_PER_MJ
    # CIL Useful Heat Value / Mazumdar linear dilution proxy
    prior_uhv_kcal = 8900.0 - 138.0 * (ash + m)
    # Goutal-type char+volatile calorific proxy
    prior_goutal_kcal = 82.0 * fc + 35.0 * vm

    # Blended Indian-calibrated thermodynamic baseline anchor for residual learning
    prior_physics_anchor = 0.55 * prior_majumder_kcal + 0.45 * prior_cfri_regime

    out = pd.DataFrame({
        # Core proximate
        "Moisture": m,
        "Volatile Matter": vm,
        "Standard Ash": ash,
        "Fixed Carbon": fc,
        # Aitchison CLR & ILR
        "CLR_Moisture": clr[:, 0],
        "CLR_Ash": clr[:, 1],
        "CLR_VM": clr[:, 2],
        "CLR_FC": clr[:, 3],
        "ILR_Organic_Inert": ilr_organic_vs_inert,
        "ILR_Rank_FC_VM": ilr_fc_vs_vm,
        "ILR_Ash_Moisture": ilr_ash_vs_m,
        # Coal chemistry ratios
        "Fuel_Ratio": fuel_ratio,
        "Combustible_Matter": combustible,
        "Inert_Matter": inert,
        "VM_daf": vm_daf,
        "FC_daf": fc_daf,
        "Ash_db": ash_db,
        "FC_db": fc_db,
        "VM_db": vm_db,
        "Ash_to_Combustible": ash_to_comb,
        "Combustible_to_Inert": comb_to_inert,
        "Parr_Mineral_Matter": parr_mm,
        "Thermal_Inert_Factor": thermal_inert_factor,
        "M_x_Ash": m_x_ash,
        "Ash_sq": ash_sq,
        "VM_daf_x_FC": vm_daf_x_fc,
        "FC_x_VM": fc_x_vm,
        "Ash_to_FC": ash_to_fc,
        "Ash_Over_35": ash_over_35,
        "Mineral_VM_Penalty": mineral_vm_penalty,
        "True_Organic_VM_Proxy": true_organic_vm_proxy,
        # Deterministic empirical priors (zero target leakage)
        "Prior_Majumder_kcal": prior_majumder_kcal,
        "Prior_CIMFR_kcal": prior_cimfr_kcal,
        "Prior_CFRI_HighMoist": prior_cfri_high_moist,
        "Prior_CFRI_LowMoist": prior_cfri_low_moist,
        "Prior_CFRI_Regime": prior_cfri_regime,
        "Prior_Parikh_kcal": prior_parikh_kcal,
        "Prior_UHV_kcal": prior_uhv_kcal,
        "Prior_Goutal_kcal": prior_goutal_kcal,
        "Prior_Physics_Anchor": prior_physics_anchor,
    }, index=df.index)

    if include_region_basis:
        basis_series = df["basis"] if "basis" in df.columns else pd.Series(["air_dried"] * len(df), index=df.index)
        region_series = df["region"] if "region" in df.columns else pd.Series(["Unknown"] * len(df), index=df.index)

        norm_basis = basis_series.map(normalize_basis_label)
        norm_reg = region_series.map(normalize_region_tag)

        out["basis_is_equilibrated"] = (norm_basis == "equilibrated").astype(np.float64)
        out["basis_is_air_dried"] = (norm_basis == "air_dried").astype(np.float64)
        out["basis_is_dry"] = (norm_basis == "dry").astype(np.float64)

        out["reg_is_jharia_dhanbad"] = (norm_reg == "Jharia/Dhanbad").astype(np.float64)
        out["reg_is_raniganj"] = (norm_reg == "Raniganj").astype(np.float64)
        out["reg_is_india"] = norm_reg.isin(["Jharia/Dhanbad", "Raniganj", "Other_India"]).astype(np.float64)
        out["reg_is_global"] = (norm_reg == "Global").astype(np.float64)

    return out


def build_single_proximate_row(
    m: float,
    vm: float,
    ash: float,
    fc: float,
    norm_basis: str,
    norm_region: str,
) -> np.ndarray:
    """Fast pure-NumPy single-row equivalent of build_proximate_features(..., include_region_basis=True)."""
    fc_s = max(float(fc), 0.05)
    vm_s = max(float(vm), 0.05)
    ash_s = max(float(ash), 0.05)
    m_s = max(float(m), 0.05)

    comp = np.array([m_s, ash_s, vm_s, fc_s], dtype=np.float64)
    comp /= comp.sum()
    log_c = np.log(comp)
    gm_l = float(log_c.mean())
    clr = log_c - gm_l

    ilr_oi = float(np.log(np.sqrt(comp[3] * comp[2]) / np.sqrt(comp[1] * comp[0])))
    ilr_rfv = float((1.0 / np.sqrt(2.0)) * np.log(comp[3] / comp[2]))
    ilr_am = float((1.0 / np.sqrt(2.0)) * np.log(comp[1] / comp[0]))

    combustible = max(fc_s + vm, 0.1)
    inert = m + ash
    dry_denom = max(100.0 - m, 1.0)

    fuel_ratio = fc_s / vm_s
    vm_daf = 100.0 * vm / combustible
    fc_daf = 100.0 * fc_s / combustible
    ash_db = 100.0 * ash / dry_denom
    fc_db = 100.0 * fc_s / dry_denom
    vm_db = 100.0 * vm / dry_denom

    ash_to_comb = ash / combustible
    comb_to_inert = combustible / max(inert, 0.1)
    parr_mm = 1.08 * ash
    thermal_inert_factor = (2.26 * m) + (0.84 * ash)
    m_x_ash = m * ash
    ash_sq = ash ** 2
    vm_daf_x_fc = vm_daf * fc_s
    fc_x_vm = fc_s * vm
    ash_to_fc = ash / fc_s

    ash_over_35 = max(0.0, ash - 35.0)
    mineral_vm_penalty = ash_over_35 * max(0.0, vm_daf - 35.0) / 100.0
    true_organic_vm_proxy = max(0.0, vm - 0.11 * ash)

    prior_majumder_kcal = (-0.03 * ash - 0.11 * m + 0.33 * vm + 0.35 * fc_s) * KCAL_PER_MJ
    prior_cimfr_kcal = 7787.75 - 197.44 * m - 77.986 * ash + 12.45 * fc_s
    prior_cfri_high_moist = (154.0 * (100.0 - (m + 1.1 * ash)) - 108.0 * m) / 1.8
    prior_cfri_low_moist = (165.0 * fc_s + 136.0 * (vm - 0.1 * ash) - 108.0 * m) / 1.8
    prior_cfri_regime = prior_cfri_low_moist if m <= 2.0 else prior_cfri_high_moist
    prior_parikh_kcal = (0.3536 * fc_s + 0.1559 * vm - 0.0078 * ash) * KCAL_PER_MJ
    prior_uhv_kcal = 8900.0 - 138.0 * (ash + m)
    prior_goutal_kcal = 82.0 * fc_s + 35.0 * vm
    prior_physics_anchor = 0.55 * prior_majumder_kcal + 0.45 * prior_cfri_regime

    return np.array([[
        m, vm, ash, fc_s,
        clr[0], clr[1], clr[2], clr[3],
        ilr_oi, ilr_rfv, ilr_am,
        fuel_ratio, combustible, inert, vm_daf, fc_daf, ash_db, fc_db, vm_db,
        ash_to_comb, comb_to_inert, parr_mm, thermal_inert_factor,
        m_x_ash, ash_sq, vm_daf_x_fc, fc_x_vm, ash_to_fc,
        ash_over_35, mineral_vm_penalty, true_organic_vm_proxy,
        prior_majumder_kcal, prior_cimfr_kcal, prior_cfri_high_moist, prior_cfri_low_moist,
        prior_cfri_regime, prior_parikh_kcal, prior_uhv_kcal, prior_goutal_kcal, prior_physics_anchor,
        1.0 if norm_basis == "equilibrated" else 0.0,
        1.0 if norm_basis == "air_dried" else 0.0,
        1.0 if norm_basis == "dry" else 0.0,
        1.0 if norm_region == "Jharia/Dhanbad" else 0.0,
        1.0 if norm_region == "Raniganj" else 0.0,
        1.0 if norm_region in ("Jharia/Dhanbad", "Raniganj", "Other_India") else 0.0,
        1.0 if norm_region == "Global" else 0.0,
    ]], dtype=np.float64)


def get_monotonic_constraints(feature_names: List[str]) -> Tuple[int, ...]:
    """
    Returns physics-consistent GBDT monotonicity vector (+1 increasing, -1 decreasing, 0 unconstrained).
    Strictly constrains Moisture (-1), Standard Ash (-1), Inert_Matter (-1), Parr_Mineral_Matter (-1),
    Thermal_Inert_Factor (-1), Ash_db (-1), Ash_to_Combustible (-1), Fixed Carbon (+1), Combustible_Matter (+1).
    """
    dec = {
        "Moisture", "Standard Ash", "Inert_Matter", "Parr_Mineral_Matter",
        "Thermal_Inert_Factor", "Ash_db", "Ash_to_Combustible", "Ash_sq", "M_x_Ash",
        "Ash_Over_35", "Mineral_VM_Penalty", "VM_daf", "VM_db", "Ash_to_FC",
        "CLR_Moisture", "CLR_Ash",
    }
    inc = {
        "Fixed Carbon", "Combustible_Matter", "Combustible_to_Inert", "FC_db",
        "Prior_Physics_Anchor", "True_Organic_VM_Proxy", "CLR_FC", "FC_daf",
        "ILR_Organic_Inert", "ILR_Rank_FC_VM", "Fuel_Ratio", "VM_daf_x_FC", "FC_x_VM",
        "Prior_Majumder_kcal", "Prior_CIMFR_kcal", "Prior_CFRI_HighMoist",
        "Prior_CFRI_LowMoist", "Prior_CFRI_Regime", "Prior_Parikh_kcal",
        "Prior_UHV_kcal", "Prior_Goutal_kcal",
    }
    constraints = []
    for col in feature_names:
        if col in dec:
            constraints.append(-1)
        elif col in inc:
            constraints.append(1)
        else:
            constraints.append(0)
    return tuple(constraints)
