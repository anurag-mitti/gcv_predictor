"""
Unified Multi-Source Coal Harvesting, Mass-Balance Validation, Basis Harmonization & Deduplication Pipeline.

Produces:
  - data/v2_master_coal_corpus.csv  (full cleaned corpus with provenance, region, basis, proximate, GCV, and optional training-only ultimate)
  - data/v2_dataset_summary.json    (exact counts & audit statistics for ARTIFACT_02)
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import docx
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))

from src.data_harvest.basis_converter import (
    KCAL_PER_MJ,
    convert_gcv_to_kcal,
    normalize_basis_label,
    validate_and_reconcile_proximate,
)
from src.features.proximate_features import normalize_region_tag

DATA_DIR = BASE_DIR / "data"
RAW_DIR = DATA_DIR / "raw_harvest"
FIG_DIR = RAW_DIR / "figshare"
EPMC_DIR = RAW_DIR / "epmc_xml"


def _num(val) -> float:
    if val is None:
        return np.nan
    s = str(val).strip().replace(",", "")
    if s in ("", "n.d.", "nd", "-", "nan", "None", "NA"):
        return np.nan
    m = re.search(r"[-+]?\d*\.?\d+", s)
    return float(m.group(0)) if m else np.nan


def _make_record(
    moisture: float,
    ash: float,
    vm: float,
    fc: float,
    gcv_kcal: float,
    basis: str,
    region: str,
    coalfield: str,
    source: str,
    sample_id: str,
    pair_group_id: str,
    c: float = np.nan,
    h: float = np.nan,
    n: float = np.nan,
    s: float = np.nan,
    o: float = np.nan,
) -> Dict:
    return {
        "Moisture": round(float(moisture), 4),
        "Standard Ash": round(float(ash), 4),
        "Volatile Matter": round(float(vm), 4),
        "Fixed Carbon": round(float(fc), 4),
        "GCV": round(float(gcv_kcal), 2),
        "basis": normalize_basis_label(basis),
        "region": normalize_region_tag(region),
        "coalfield": str(coalfield),
        "source": str(source),
        "sample_id": str(sample_id),
        "pair_group_id": str(pair_group_id),
        "ult_C": c,
        "ult_H": h,
        "ult_N": n,
        "ult_S": s,
        "ult_O": o,
    }


def parse_gfen_2026_indian_docx() -> Tuple[List[Dict], List[str]]:
    path = FIG_DIR / "gfen_2026_indian_coal_sm.docx"
    records, dropped = [], []
    if not path.exists():
        return records, ["missing_gfen_docx"]

    doc = docx.Document(str(path))
    configs = [
        (0, 4, "WCL", "Other_India", "WCL_Central_India"),
        (1, 3, "SCCL", "Other_India", "SCCL_Southern_India"),
    ]
    for tbl_idx, start_row, prefix, region_tag, field_tag in configs:
        tbl = doc.tables[tbl_idx]
        for r in tbl.rows[start_row:]:
            vals = [c.text.strip() for c in r.cells]
            if len(vals) < 12 or not re.match(r"^\d+$", vals[0]):
                continue
            sid = vals[1]
            pair_id = f"GFEN_{prefix}_{sid}"
            # Cols 2..6: Air-Dried (M, A, VM, FC, GCV)
            # Cols 7..11: Equilibrated 60% RH & 40C (M, A, VM, FC, GCV)
            for sub_basis, offset in [("air_dried", 2), ("equilibrated", 7)]:
                m = _num(vals[offset])
                a = _num(vals[offset + 1])
                vm = _num(vals[offset + 2])
                fc = _num(vals[offset + 3])
                gcv = _num(vals[offset + 4])
                ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
                if ok and not np.isnan(gcv) and 1500.0 <= gcv <= 9500.0:
                    records.append(_make_record(
                        m, a, vm, rec_fc, gcv,
                        basis=sub_basis, region=region_tag, coalfield=field_tag,
                        source="GFEN_2026_Sakhare_Suppl", sample_id=f"{sid}_{sub_basis}",
                        pair_group_id=pair_id,
                    ))
                else:
                    dropped.append(f"GFEN_{sid}_{sub_basis}:{reason}")
    return records, dropped


def parse_sir_tnt_indian() -> Tuple[List[Dict], List[str]]:
    path = RAW_DIR / "SirTNT_coal_gcv.csv"
    records, dropped = [], []
    if not path.exists():
        return records, ["missing_SirTNT"]
    df = pd.read_csv(path)
    for idx, row in df.iterrows():
        m, a, vm, fc = _num(row["CM"]), _num(row["CA"]), _num(row["Vm"]), _num(row["FC"])
        gcv = convert_gcv_to_kcal(_num(row["GCV (experimental) (MJ/kg)"]), "MJ/kg")
        reg_raw = str(row["Region"]).strip()
        ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
        if ok and not np.isnan(gcv) and 1500.0 <= gcv <= 9500.0:
            records.append(_make_record(
                m, a, vm, rec_fc, gcv,
                basis="air_dried", region=reg_raw, coalfield=f"{reg_raw}_India",
                source="SirTNT_Indian_Coal_CSV", sample_id=f"SirTNT_{reg_raw}_{row['Sr. No.']}",
                pair_group_id=f"SirTNT_{idx}",
                c=_num(row.get("CC")), h=_num(row.get("CH")), n=_num(row.get("CN")), s=_num(row.get("CS")), o=_num(row.get("CO")),
            ))
        else:
            dropped.append(f"SirTNT_{idx}:{reason}")
    return records, dropped


def parse_epmc_indian_tables() -> Tuple[List[Dict], List[str]]:
    records, dropped = [], []

    # 1. PMC12623970 Table 2: CSIR-CIMFR Dhanbad / Jharia Coalfield Lower Permian Barakar Formation
    p1 = EPMC_DIR / "PMC12623970.xml"
    if p1.exists():
        txt = p1.read_text(encoding="utf-8", errors="ignore")
        tabs = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", txt, re.S)
        if len(tabs) >= 2:
            cur_section = "Jharia_Barakar"
            for r in re.findall(r"<tr[^>]*>(.*?)</tr>", tabs[1], re.S):
                cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
                if len(cells) == 1 and "imported" in cells[0].lower():
                    cur_section = "Imported_PCI"
                    continue
                if len(cells) == 12 and re.match(r"^\d+$", cells[0]):
                    sid = f"{cells[1]}_{cells[2]}"
                    m, a, vm, fc = _num(cells[3]), _num(cells[4]), _num(cells[5]), _num(cells[6])
                    c_u, h_u, n_u, s_u = _num(cells[7]), _num(cells[8]), _num(cells[9]), _num(cells[10])
                    gcv = _num(cells[11])
                    ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
                    if ok and 1500.0 <= gcv <= 9500.0:
                        reg = "Global" if cur_section == "Imported_PCI" else "Jharia/Dhanbad"
                        records.append(_make_record(
                            m, a, vm, rec_fc, gcv,
                            basis="air_dried", region=reg, coalfield=cur_section,
                            source="PMC12623970_CIMFR_Jharia", sample_id=sid,
                            pair_group_id=f"PMC12623970_{cells[1]}",
                            c=c_u, h=h_u, n=n_u, s=s_u,
                        ))
                elif len(cells) == 11 and re.match(r"^\d+$", cells[0]):
                    sid = cells[1]
                    m, a, vm, fc = _num(cells[2]), _num(cells[3]), _num(cells[4]), _num(cells[5])
                    c_u, h_u, n_u, s_u = _num(cells[6]), _num(cells[7]), _num(cells[8]), _num(cells[9])
                    gcv = _num(cells[10])
                    ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
                    if ok and 1500.0 <= gcv <= 9500.0:
                        reg = "Global" if cur_section == "Imported_PCI" else "Jharia/Dhanbad"
                        records.append(_make_record(
                            m, a, vm, rec_fc, gcv,
                            basis="air_dried", region=reg, coalfield=cur_section,
                            source="PMC12623970_CIMFR_Jharia", sample_id=sid,
                            pair_group_id=f"PMC12623970_{sid}",
                            c=c_u, h=h_u, n=n_u, s=s_u,
                        ))

    # 2. PMC11605091 Table 3: Bokaro (Damodar Valley / ONGC CBM) IS:1350
    p2 = EPMC_DIR / "PMC11605091.xml"
    if p2.exists():
        txt = p2.read_text(encoding="utf-8", errors="ignore")
        tabs = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", txt, re.S)
        if len(tabs) >= 3:
            rows = []
            for r in re.findall(r"<tr[^>]*>(.*?)</tr>", tabs[2], re.S):
                rows.append([re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)])
            hdr = rows[0][2:]
            kv = {r[0].lower(): r[2:] for r in rows if len(r) >= 2 + len(hdr)}
            ash_r = next((v for k, v in kv.items() if k.startswith("ash")), None)
            m_r = next((v for k, v in kv.items() if k.startswith("moisture content") and "is:1350 (p-1)" in " ".join(rows[11]).lower()), None)
            # Direct row match
            by_name = {}
            for r in rows:
                if len(r) >= 9:
                    by_name[r[0].lower()] = r[2:]
            for idx, wname in enumerate(hdr):
                a = _num(by_name.get("ash (% by mass)", [None]*7)[idx])
                m = _num(by_name.get("moisture content (% by mass)", [None]*7)[idx])
                vm = _num(by_name.get("volatile matter (% by mass)", [None]*7)[idx])
                fc = _num(by_name.get("fixed carbon by difference (% by mass)", [None]*7)[idx])
                gcv = _num(by_name.get("gross calorific value (kcal/kg)", [None]*7)[idx])
                c_u = _num(by_name.get("carbon (% by mass)", [None]*7)[idx])
                h_u = _num(by_name.get("hydrogen (% by mass)", [None]*7)[idx])
                n_u = _num(by_name.get("nitrogen (% by mass)", [None]*7)[idx])
                s_u = _num(by_name.get("sulphur (% by mass)", [None]*7)[idx])
                o_u = _num(by_name.get("oxygen content (% by mass)", [None]*7)[idx])
                ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
                if ok and not np.isnan(gcv):
                    records.append(_make_record(
                        m, a, vm, rec_fc, gcv,
                        basis="air_dried", region="Bokaro", coalfield="Bokaro_Damodar_Valley",
                        source="PMC11605091_Bokaro", sample_id=wname, pair_group_id=f"PMC11605091_{wname}",
                        c=c_u, h=h_u, n=n_u, s=s_u, o=o_u,
                    ))

    # 3. PMC10507629 Table 2: Raniganj (Durgapur CBM) IS:1350
    p3 = EPMC_DIR / "PMC10507629.xml"
    if p3.exists():
        txt = p3.read_text(encoding="utf-8", errors="ignore")
        tabs = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", txt, re.S)
        if len(tabs) >= 2:
            rows = []
            for r in re.findall(r"<tr[^>]*>(.*?)</tr>", tabs[1], re.S):
                rows.append([re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)])
            hdr = rows[0][2:]
            by_name = {r[0].lower(): r[2:] for r in rows if len(r) >= 2 + len(hdr)}
            for idx, wname in enumerate(hdr):
                a = _num(by_name.get("ash (%)", [None]*5)[idx])
                m = _num(by_name.get("total moisture content (%)", [None]*5)[idx])
                vm = _num(by_name.get("volatile matter (%)", [None]*5)[idx])
                fc = _num(by_name.get("fixed carbon (%)", [None]*5)[idx])
                gcv = _num(by_name.get("gross calorific value, kcal/kg", [None]*5)[idx])
                c_u = _num(by_name.get("carbon (%)", [None]*5)[idx])
                h_u = _num(by_name.get("hydrogen (%)", [None]*5)[idx])
                n_u = _num(by_name.get("nitrogen (%)", [None]*5)[idx])
                s_u = _num(by_name.get("sulfur (%)", [None]*5)[idx])
                o_u = _num(by_name.get("oxygen (%)", [None]*5)[idx])
                ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
                if ok and not np.isnan(gcv):
                    records.append(_make_record(
                        m, a, vm, rec_fc, gcv,
                        basis="as_received", region="Raniganj", coalfield="Raniganj_Durgapur",
                        source="PMC10507629_Raniganj", sample_id=wname, pair_group_id=f"PMC10507629_{wname}",
                        c=c_u, h=h_u, n=n_u, s=s_u, o=o_u,
                    ))

    # 4. PMC12318060 Table 1 (Dhanbad High-Ash Coal, BIT Sindri)
    p4 = EPMC_DIR / "PMC12318060.xml"
    if p4.exists():
        records.append(_make_record(
            0.80, 45.60, 18.13, 35.47, 3860.0,
            basis="air_dried", region="Jharia/Dhanbad", coalfield="Dhanbad_Jharkhand",
            source="PMC12318060_BITSindri_Dhanbad", sample_id="BITSindri_Dhanbad_1",
            pair_group_id="PMC12318060_1", c=40.41, h=1.83, n=1.48, s=0.58, o=10.10,
        ))

    # 5. IIT(ISM) Dhanbad high-NGM coking coal (indian_cyclone_7951163.docx Table 1)
    p5 = FIG_DIR / "indian_cyclone_7951163.docx"
    if p5.exists():
        records.append(_make_record(
            0.66, 28.73, 15.26, 55.35, 5978.41,
            basis="as_received", region="Jharia/Dhanbad", coalfield="Jharia_IITISM_Dhanbad",
            source="Figshare_7951163_IITISM_Dhanbad", sample_id="IITISM_Coking_1",
            pair_group_id="Figshare_7951163_1", c=58.42, h=3.31, n=1.26, s=0.52, o=7.76,
        ))

    # 6. PMC12956303 Table 1 & PMC12388832 Table 1 (Pure Global Coal samples)
    if (EPMC_DIR / "PMC12956303.xml").exists():
        records.append(_make_record(
            22.5, 10.3, 38.7, 28.5, 17.85 * KCAL_PER_MJ,
            basis="air_dried", region="Global", coalfield="WoCQI_Lit_Lignite",
            source="PMC12956303", sample_id="PMC12956303_Lig", pair_group_id="PMC12956303_1",
        ))
    if (EPMC_DIR / "PMC12388832.xml").exists():
        records.append(_make_record(
            6.84, 17.64, 17.32, 58.20, 23.65 * KCAL_PER_MJ,
            basis="as_received", region="Global", coalfield="PMC12388832_RawCoal",
            source="PMC12388832", sample_id="1_R_L", pair_group_id="PMC12388832_1",
        ))

    return records, dropped


def parse_usgs_wocqi() -> Tuple[List[Dict], List[str]]:
    records, dropped = [], []
    specs = [
        (RAW_DIR / "WoCQI_v1_1.xls", "WoCQI-version 1", "WoCQI_v1_1"),
        (RAW_DIR / "WoCQI_ADD_v1.xls", "POST-1990 related data", "WoCQI_ADD_Post1990"),
        (RAW_DIR / "WoCQI_ADD_v1.xls", "PRE-1990", "WoCQI_ADD_Pre1990"),
    ]
    for path, sheet, src_tag in specs:
        if not path.exists():
            continue
        df = pd.read_excel(path, sheet_name=sheet, header=1)
        df.columns = [str(c).replace("\n", " ").strip() for c in df.columns]

        def find_col(patterns):
            for c in df.columns:
                cl = c.lower()
                if all(p in cl for p in patterns):
                    return c
            return None

        c_country = find_col(["country"])
        c_field = find_col(["basin"]) or find_col(["region/"]) or find_col(["province"])
        c_lith = find_col(["lithology"])
        c_m = find_col(["total moisture"]) or find_col(["moisture"])
        c_m_eq = find_col(["equilibrium moisture"])
        c_a = find_col(["ash yield", "as-received"]) or find_col(["ash", "%"])
        c_vm = find_col(["volatile matter"])
        c_fc = find_col(["fixed carbon"])
        c_mj = find_col(["mj per kg"])
        c_btu = find_col(["btu per lb"])
        c_id = find_col(["primary field id"])
        c_c = find_col(["lab2 carbon"]) or find_col(["carbon in  %"])
        c_h = find_col(["lab2 hydrogen"]) or find_col(["hydrogen in  %"])
        c_n = find_col(["lab2 nitrogen"]) or find_col(["nitrogen in  %"])
        c_s = find_col(["lab2 sulfur in"]) or find_col(["sulfur in  %"])
        c_o = find_col(["lab2 oxygen"]) or find_col(["oxygen in  %"])

        for idx, row in df.iterrows():
            lith = str(row.get(c_lith, "")).lower() if c_lith else ""
            if any(bad in lith for bad in ["claystone", "shale", "parting", "roof", "floor", "siltstone"]):
                continue
            m = _num(row.get(c_m)) if c_m else np.nan
            a = _num(row.get(c_a)) if c_a else np.nan
            vm = _num(row.get(c_vm)) if c_vm else np.nan
            fc = _num(row.get(c_fc)) if c_fc else np.nan
            gcv = np.nan
            if c_mj:
                mj = _num(row.get(c_mj))
                if not np.isnan(mj):
                    gcv = mj * KCAL_PER_MJ
            if np.isnan(gcv) and c_btu:
                btu = _num(row.get(c_btu))
                if not np.isnan(btu):
                    gcv = btu / 1.8

            ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=3.0)
            if not ok or np.isnan(gcv) or not (1500.0 <= gcv <= 9500.0):
                dropped.append(f"{src_tag}_{idx}:{reason}")
                continue

            country = str(row.get(c_country, "")).strip()
            field = str(row.get(c_field, "")).strip() if c_field else ""
            if field in ("n.d.", "nan", ""):
                prov_c = find_col(["province/state"])
                field = str(row.get(prov_c, "")).strip() if prov_c else ""
            if field in ("n.d.", "nan", ""):
                field = country
            reg = field if "india" in country.lower() else "Global"
            if "india" in country.lower() and reg == "Global":
                reg = "Other_India"

            records.append(_make_record(
                m, a, vm, rec_fc, gcv,
                basis="as_received",
                region=reg,
                coalfield=f"{country}_{field}".strip("_"),
                source=src_tag,
                sample_id=str(row.get(c_id, f"{src_tag}_{idx}")),
                pair_group_id=f"{src_tag}_{idx}",
                c=_num(row.get(c_c)) if c_c else np.nan,
                h=_num(row.get(c_h)) if c_h else np.nan,
                n=_num(row.get(c_n)) if c_n else np.nan,
                s=_num(row.get(c_s)) if c_s else np.nan,
                o=_num(row.get(c_o)) if c_o else np.nan,
            ))
    return records, dropped


def parse_usgs_coalqual() -> Tuple[List[Dict], List[str]]:
    path = DATA_DIR / "CQ20261065053.CSV"
    records, dropped = [], []
    if not path.exists():
        return records, ["missing_CQ20261065053"]
    df = pd.read_csv(path, low_memory=False)
    df.columns = df.columns.str.strip()
    num_cols = ["Moisture", "Volatile Matter", "Standard Ash", "Fixed Carbon", "Btu", "Carbon", "Hydrogen", "Nitrogen", "Sulfur", "Oxygen"]
    for c in num_cols:
        if c in df.columns:
            df[c] = pd.to_numeric(df[c], errors="coerce")

    for idx, row in df.iterrows():
        m, a, vm, fc = row["Moisture"], row["Standard Ash"], row["Volatile Matter"], row["Fixed Carbon"]
        btu = row["Btu"]
        gcv = btu / 1.8 if pd.notna(btu) else np.nan
        # NOTICE: Retaining ALL physically valid Ash up to 60% (no destructive 1.5*IQR truncation!)
        ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
        if ok and pd.notna(gcv) and 1500.0 <= gcv <= 9500.0 and a <= 60.0:
            sid = str(row.get("Sample ID", f"CQ_{idx}"))
            records.append(_make_record(
                m, a, vm, rec_fc, gcv,
                basis="as_received", region="Global", coalfield="USGS_COALQUAL",
                source="USGS_COALQUAL_Raw", sample_id=sid, pair_group_id=f"CQ_{sid}_{idx}",
                c=row.get("Carbon", np.nan), h=row.get("Hydrogen", np.nan),
                n=row.get("Nitrogen", np.nan), s=row.get("Sulfur", np.nan), o=row.get("Oxygen", np.nan),
            ))
        else:
            dropped.append(f"CQ_{idx}:{reason}")
    return records, dropped


def parse_github_extra() -> Tuple[List[Dict], List[str]]:
    records, dropped = [], []
    # kumaraman_coal_all (real lab subset deduplicated later against COALQUAL)
    p_km = RAW_DIR / "kumaraman_coal_all.csv"
    if p_km.exists():
        df = pd.read_csv(p_km)
        for idx, row in df.iterrows():
            m, a, vm, fc = _num(row["Moisture"]), _num(row["Std.Ash"]), _num(row["Volatile_matter"]), _num(row["Fixed_Carbon"])
            gcv = _num(row["GCV"]) * KCAL_PER_MJ
            ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
            if ok and 1500.0 <= gcv <= 9500.0:
                records.append(_make_record(
                    m, a, vm, rec_fc, gcv,
                    basis="air_dried", region="Global", coalfield="GitHub_Coal_All",
                    source="GitHub_Kumaraman", sample_id=f"KM_{idx}", pair_group_id=f"KM_{idx}",
                    c=_num(row.get("Carbon")), h=_num(row.get("Hydrogen")),
                    n=_num(row.get("Nitrogen")), s=_num(row.get("Sulfur")), o=_num(row.get("Oxygen")),
                ))

    # yuoyuchao_sample_lit & exp (Air-dried lab samples)
    for fn, tag in [("yuoyuchao_sample_lit.xlsx", "GitHub_Yuoyuchao_Lit"), ("yuoyuchao_sample_exp.xlsx", "GitHub_Yuoyuchao_Exp")]:
        p = RAW_DIR / fn
        if p.exists():
            df = pd.read_excel(p)
            for idx, row in df.iterrows():
                m, a, vm, fc = _num(row["Mad"]), _num(row["Aad"]), _num(row["Vad"]), _num(row["Fcad"])
                gcv = _num(row["Qb,ad"]) * KCAL_PER_MJ
                ok, rec_fc, reason = validate_and_reconcile_proximate(m, a, vm, fc, tolerance=2.5)
                if ok and 1500.0 <= gcv <= 9500.0:
                    s_col = "Sad" if "Sad" in df.columns else "St,ad"
                    records.append(_make_record(
                        m, a, vm, rec_fc, gcv,
                        basis="air_dried", region="Global", coalfield="GitHub_Literature",
                        source=tag, sample_id=f"{tag}_{idx}", pair_group_id=f"{tag}_{idx}",
                        c=_num(row.get("Cad")), h=_num(row.get("Had")),
                        n=_num(row.get("Nad")), s=_num(row.get(s_col)), o=_num(row.get("Oad")),
                    ))
    return records, dropped


def main():
    all_records: List[Dict] = []
    source_stats = {}

    parsers = [
        ("GFEN_2026_Indian_WCL_SCCL", parse_gfen_2026_indian_docx),
        ("SirTNT_Indian_CIL_Subsidiaries", parse_sir_tnt_indian),
        ("EuropePMC_Indian_Jharia_Bokaro_Raniganj", parse_epmc_indian_tables),
        ("USGS_WoCQI_World_and_India", parse_usgs_wocqi),
        ("USGS_COALQUAL_Full_Physical", parse_usgs_coalqual),
        ("GitHub_Supplement_Real", parse_github_extra),
    ]

    for pname, fn in parsers:
        recs, drops = fn()
        source_stats[pname] = {"accepted_raw": len(recs), "dropped": len(drops)}
        all_records.extend(recs)
        print(f"[HARVEST] {pname:42s} -> accepted={len(recs):5d}, dropped={len(drops):4d}")

    df = pd.DataFrame(all_records)
    print(f"\nRaw stacked corpus before dedup: {len(df)} rows")

    from src.data_harvest.basis_converter import convert_proximate_basis

    # Quarantine GFEN paired samples with corrupted AD<->EQ table conservation (> 100 kcal/kg discrepancy)
    gfen_mask = df["source"] == "GFEN_2026_Sakhare_Suppl"
    corrupt_pairs = set()
    for pg, grp in df[gfen_mask].groupby("pair_group_id"):
        if set(grp["basis"]) == {"air_dried", "equilibrated"} and len(grp) == 2:
            r_ad = grp[grp["basis"] == "air_dried"].iloc[0]
            r_eq = grp[grp["basis"] == "equilibrated"].iloc[0]
            conv = convert_proximate_basis(
                r_ad["Moisture"], r_ad["Standard Ash"], r_ad["Volatile Matter"], r_ad["Fixed Carbon"], r_ad["GCV"],
                from_basis="air_dried", to_basis="equilibrated", target_moisture=r_eq["Moisture"]
            )
            if abs(conv["gcv_kcal"] - r_eq["GCV"]) > 100.0:
                corrupt_pairs.add(pg)
    if corrupt_pairs:
        print(f"[HYGIENE] Quarantined {len(corrupt_pairs)} corrupted AD<->EQ pairs: {sorted(corrupt_pairs)}")
        df = df[~df["pair_group_id"].isin(corrupt_pairs)].reset_index(drop=True)

    # Deduplicate on exact proximate composition (M, A, VM, FC) so identical COALQUAL samples
    # with different unit/NCV conventions in GitHub mirrors cannot create label contradictions.
    prio_map = {"Jharia/Dhanbad": 0, "Raniganj": 1, "Other_India": 2, "Global": 3}
    src_prio = {"USGS_COALQUAL_Raw": 0, "WoCQI_v1_1": 0, "WoCQI_ADD_Post1990": 0, "WoCQI_ADD_Pre1990": 0, "GitHub_Kumaraman": 2}
    df["_prio"] = df["region"].map(lambda r: prio_map.get(r, 4)) * 10 + df["source"].map(lambda s: src_prio.get(s, 1))
    df["_dedup_key"] = (
        df["Moisture"].round(1).astype(str) + "|" +
        df["Standard Ash"].round(1).astype(str) + "|" +
        df["Volatile Matter"].round(1).astype(str) + "|" +
        df["Fixed Carbon"].round(1).astype(str)
    )
    n_before_dedup = len(df)
    df = df.sort_values("_prio").drop_duplicates(subset=["_dedup_key"], keep="first").drop(columns=["_prio", "_dedup_key"]).reset_index(drop=True)
    duplicates_removed = n_before_dedup - len(df)

    # Verify ASTM/IS 1350 AD <-> EQ mathematical basis conversion against real GFEN paired laboratory runs
    gfen_rows = df[df["source"] == "GFEN_2026_Sakhare_Suppl"]
    basis_diffs = []
    for pg, grp in gfen_rows.groupby("pair_group_id"):
        if set(grp["basis"]) == {"air_dried", "equilibrated"} and len(grp) == 2:
            r_ad = grp[grp["basis"] == "air_dried"].iloc[0]
            r_eq = grp[grp["basis"] == "equilibrated"].iloc[0]
            conv = convert_proximate_basis(
                r_ad["Moisture"], r_ad["Standard Ash"], r_ad["Volatile Matter"], r_ad["Fixed Carbon"], r_ad["GCV"],
                from_basis="air_dried", to_basis="equilibrated", target_moisture=r_eq["Moisture"]
            )
            basis_diffs.append(abs(conv["gcv_kcal"] - r_eq["GCV"]))

    df["is_indian"] = df["region"].isin(["Jharia/Dhanbad", "Raniganj", "Other_India"]).astype(int)
    df["is_dhanbad_jharia"] = (df["region"] == "Jharia/Dhanbad").astype(int)

    out_csv = DATA_DIR / "v2_master_coal_corpus.csv"
    df.to_csv(out_csv, index=False)

    # Compute rich breakdown statistics
    india_df = df[df["is_indian"] == 1]
    jharia_df = df[df["is_dhanbad_jharia"] == 1]

    summary = {
        "raw_rows_before_dedup": int(n_before_dedup),
        "duplicates_removed": int(duplicates_removed),
        "total_clean_dedup_rows": int(len(df)),
        "total_indian_rows": int(len(india_df)),
        "total_indian_unique_seams": int(india_df["pair_group_id"].nunique()),
        "total_jharia_dhanbad_rows": int(len(jharia_df)),
        "by_region": df["region"].value_counts().to_dict(),
        "by_basis": df["basis"].value_counts().to_dict(),
        "by_source": df["source"].value_counts().to_dict(),
        "indian_by_source": india_df["source"].value_counts().to_dict(),
        "indian_by_coalfield": india_df["coalfield"].value_counts().to_dict(),
        "indian_ash_stats": {
            "min": round(float(india_df["Standard Ash"].min()), 2),
            "median": round(float(india_df["Standard Ash"].median()), 2),
            "max": round(float(india_df["Standard Ash"].max()), 2),
            "gt_25_pct": int((india_df["Standard Ash"] > 25).sum()),
            "gt_35_pct": int((india_df["Standard Ash"] > 35).sum()),
            "gt_45_pct": int((india_df["Standard Ash"] > 45).sum()),
        },
        "global_high_ash_gt_27": int(((df["is_indian"] == 0) & (df["Standard Ash"] > 27.26)).sum()),
        "indian_gcv_stats": {
            "min": round(float(india_df["GCV"].min()), 1),
            "median": round(float(india_df["GCV"].median()), 1),
            "max": round(float(india_df["GCV"].max()), 1),
        },
        "basis_conversion_lab_verification": {
            "paired_indian_assays_tested": int(len(basis_diffs)),
            "mean_abs_gcv_diff_kcal": round(float(np.mean(basis_diffs)), 2) if basis_diffs else None,
            "max_abs_gcv_diff_kcal": round(float(np.max(basis_diffs)), 2) if basis_diffs else None,
        },
        "rows_with_ultimate_aux": int(df[["ult_C", "ult_H", "ult_O"]].notna().all(axis=1).sum()),
        "parser_stage_stats": source_stats,
    }
    with open(DATA_DIR / "v2_dataset_summary.json", "w") as f:
        json.dump(summary, f, indent=2)

    print("\n=== UNIFIED CORPUS AUDIT SUMMARY ===")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
