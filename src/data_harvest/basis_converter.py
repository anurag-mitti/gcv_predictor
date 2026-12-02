"""
ASTM D3180 / IS 1350 Part I & Part II Basis Conversion & Mass-Balance Validation Utilities.

Standardizes coal Proximate Analysis (Moisture M, Ash A, Volatile Matter VM, Fixed Carbon FC)
and Gross Calorific Value (GCV) across four laboratory reporting bases:
  - 'as_received' (ar): Total moisture M_ar
  - 'equilibrated' (eq): Indian CIL standard Equilibrated at 40 C, 60% RH (M_eq)
  - 'air_dried' (ad): Standard air-dried analytical lab basis (M_ad)
  - 'dry' (db): Moisture-free basis (M_db = 0)
"""

from typing import Dict, Optional, Tuple
import numpy as np
import pandas as pd

KCAL_PER_MJ = 238.8458966275
KCAL_PER_BTU_LB = 1.0 / 1.8

VALID_BASES = ("equilibrated", "air_dried", "as_received", "dry")


def convert_gcv_to_kcal(value: float, unit: str = "kcal/kg") -> float:
    """Converts GCV from kcal/kg, MJ/kg, J/g, kJ/kg, or Btu/lb to kcal/kg."""
    u = unit.strip().lower().replace(" ", "")
    if u in ("kcal/kg", "kcalkg", "kcal"):
        return float(value)
    if u in ("mj/kg", "mjkg", "kj/g"):
        return float(value) * KCAL_PER_MJ
    if u in ("j/g", "jg", "kj/kg", "kjkg"):
        return float(value) * (KCAL_PER_MJ / 1000.0)
    if u in ("btu/lb", "btulb", "btu"):
        return float(value) * KCAL_PER_BTU_LB
    raise ValueError(f"Unsupported GCV unit: {unit}")


def normalize_basis_label(basis: Optional[str], strict: bool = False) -> str:
    """Maps variant reporting basis strings onto canonical basis names."""
    if basis is None or str(basis).strip().lower() in ("", "nan", "none", "unknown"):
        return "air_dried"
    b = str(basis).strip().lower()
    if any(k in b for k in ("eq", "equil", "60%", "40c", "40°c")):
        return "equilibrated"
    if any(k in b for k in ("air", "ad", "adb", "as-determined", "as determined")):
        return "air_dried"
    if any(k in b for k in ("received", "ar", "arb")):
        return "as_received"
    if b in ("d", "db", "dry", "dry basis"):
        return "dry"
    if strict:
        raise ValueError(f"Unsupported reporting basis '{basis}'. Valid bases: equilibrated, air_dried, as_received, dry.")
    return "air_dried"


def convert_proximate_basis(
    moisture: float,
    ash: float,
    vm: float,
    fc: Optional[float],
    gcv_kcal: Optional[float],
    from_basis: str,
    to_basis: str,
    target_moisture: Optional[float] = None,
) -> Dict[str, float]:
    """
    Exact ASTM D3180 / IS 1350 conversion of M, A, VM, FC, and GCV between reporting bases.

    Formula (conservation of dry-substance mass fraction):
        factor = (100 - M_to) / (100 - M_from)
        X_to = X_from * factor   for X in {A, VM, FC, GCV}

    Note on Equilibrated vs Air-Dried when target_moisture is omitted:
      - Converting TO 'dry': M_to = 0.0
      - Converting FROM 'dry' TO moist basis: requires target_moisture; defaults to M_to = 5.0%
        for Equilibrated Indian coal if unspecified.
      - Converting between 'as_received', 'air_dried', and 'equilibrated':
        If M_from and M_to coincide (no separate TM vs IM given), converts via dry intermediate
        if target_moisture is provided; otherwise treats inherent equilibrated/air-dried moisture
        directly when converting to dry/daf or applying slight equilibrium moisture adjustment.
    """
    src = normalize_basis_label(from_basis)
    dst = normalize_basis_label(to_basis)

    m_in = float(moisture)
    a_in = float(ash)
    vm_in = float(vm)
    fc_in = float(100.0 - (m_in + a_in + vm_in)) if fc is None or pd.isna(fc) else float(fc)

    if src == "dry":
        m_from = 0.0
    else:
        m_from = m_in

    if src == dst and target_moisture is None:
        return {
            "moisture": m_in,
            "ash": a_in,
            "vm": vm_in,
            "fc": fc_in,
            "gcv_kcal": float(gcv_kcal) if gcv_kcal is not None else np.nan,
        }

    if dst == "dry":
        m_to = 0.0
    elif target_moisture is not None:
        m_to = float(target_moisture)
    elif src == "dry" and dst in ("equilibrated", "air_dried", "as_received"):
        m_to = 5.0 if dst == "equilibrated" else 4.0
    else:
        # When inherent moisture is preserved across air_dried <-> equilibrated without an external TM/EQ delta,
        # ASTM D3180 identity holds for the given moisture level unless equilibrium delta is known.
        m_to = m_from

    denom = 100.0 - m_from
    if denom <= 1.0:
        raise ValueError(f"Invalid source moisture {m_from}% preventing basis conversion.")

    factor = (100.0 - m_to) / denom
    a_out = a_in * factor
    vm_out = vm_in * factor
    fc_out = fc_in * factor
    # Enforce exact closure after floating-point scaling
    fc_out = max(0.0, 100.0 - (m_to + a_out + vm_out))
    gcv_out = float(gcv_kcal) * factor if gcv_kcal is not None and not pd.isna(gcv_kcal) else np.nan

    return {
        "moisture": round(m_to, 4),
        "ash": round(a_out, 4),
        "vm": round(vm_out, 4),
        "fc": round(fc_out, 4),
        "gcv_kcal": round(gcv_out, 2) if not np.isnan(gcv_out) else np.nan,
    }


def validate_and_reconcile_proximate(
    m: float,
    a: float,
    vm: float,
    fc: Optional[float],
    tolerance: float = 2.5,
) -> Tuple[bool, Optional[float], str]:
    """
    Validates M + A + VM + FC mass balance closure and physical feasibility.
    Returns (is_valid, reconciled_fc, reason).
    """
    if any(pd.isna(x) for x in (m, a, vm)):
        return False, None, "missing_core_proximate"
    if not (0.0 <= m <= 55.0 and 0.2 <= a <= 70.0 and 1.0 <= vm <= 65.0):
        return False, None, "out_of_physical_range"

    ma_vm = m + a + vm
    if ma_vm >= 99.5:
        return False, None, "combustible_char_nonpositive"

    calc_fc = 100.0 - ma_vm
    if fc is None or pd.isna(fc):
        return True, round(calc_fc, 4), "fc_computed_from_difference"

    if abs((ma_vm + fc) - 100.0) > tolerance:
        return False, None, f"mass_balance_violation_sum={ma_vm + fc:.2f}"

    if fc <= 0.5:
        return False, None, "fc_nonpositive"

    return True, round(float(fc), 4), "ok"
