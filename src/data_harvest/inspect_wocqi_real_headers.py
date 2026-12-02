import subprocess
import urllib.request
import urllib.parse
import json
import re
from pathlib import Path
import pandas as pd

RAW_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest")

print("=== 1. PARSE WoCQI HEADERS & INDIA ROWS ===")
for fname, sheet in [("WoCQI_v1_1.xls", "WoCQI-version 1"), ("WoCQI_ADD_v1.xls", "POST-1990 related data"), ("WoCQI_ADD_v1.xls", "PRE-1990")]:
    df_raw = pd.read_excel(RAW_DIR / fname, sheet_name=sheet, header=None)
    # Find header row containing 'Country' or 'Sample'
    hdr_idx = None
    for idx in range(min(10, len(df_raw))):
        row_str = " ".join(str(x) for x in df_raw.iloc[idx].values)
        if "Country" in row_str or "PROVINCE" in row_str.upper() or "ASH" in row_str.upper():
            hdr_idx = idx
            break
    print(f"\nFile={fname} Sheet={sheet} hdr_idx={hdr_idx}")
    if hdr_idx is not None:
        df = pd.read_excel(RAW_DIR / fname, sheet_name=sheet, header=hdr_idx)
        cols = [str(c).replace("\n", " ").strip() for c in df.columns]
        df.columns = cols
        print("Cols(0:28):", cols[:28])
        country_cols = [c for c in cols if "country" in c.lower()]
        for cc in country_cols:
            india_rows = df[df[cc].astype(str).str.contains("India", case=False, na=False)]
            print(f"  India rows in {cc}: {len(india_rows)} / {len(df)}")
            if len(india_rows) > 0:
                show_cols = [c for c in cols if any(k in c.lower() for k in ["country", "province", "basin", "coalfield", "seam", "moist", "ash", "volat", "fixed", "btu", "mj", "calor", "carbon", "hydrogen"])]
                print(india_rows[show_cols[:14]].head(5).to_string())

print("\n=== 2. SirTNT REGIONS ===")
st = pd.read_csv(RAW_DIR / "SirTNT_coal_gcv.csv")
print("Regions:", st["Region"].value_counts().to_dict())
print(st.groupby("Region")[["CM", "CA", "Vm", "FC", "GCV (experimental) (MJ/kg)"]].agg(["count", "mean", "min", "max"]).to_string())

print("\n=== 3. KUMARAMAN_COAL_ALL STATS ===")
km = pd.read_csv(RAW_DIR / "kumaraman_coal_all.csv")
print(km.describe().to_string())
print("Ash > 27%:", (km["Std.Ash"] > 27).sum(), "| Ash > 35%:", (km["Std.Ash"] > 35).sum())

print("\n=== 4. EUROPE PMC XML CHECK ON INDIAN PAPERS ===")
for pmcid in ["PMC12623970", "PMC11375695", "PMC10776611", "PMC9005618", "PMC12947181"]:
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
    res = subprocess.run(["curl.exe", "-sL", "--max-time", "20", url], capture_output=True, text=True, errors="ignore")
    tables = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", res.stdout, re.S)
    print(f"  {pmcid}: xml_len={len(res.stdout)}, tables={len(tables)}")
    for ti, t in enumerate(tables):
        cap = re.sub(r"<[^>]+>", " ", "".join(re.findall(r"<caption>(.*?)</caption>", t, re.S))).strip()
        if any(k in t.lower() for k in ["ash", "moisture", "volatile", "calorific", "gcv", "jharia", "raniganj", "talcher", "mj/kg", "kcal"]):
            rows = t.count("<tr")
            print(f"    Table {ti+1} (rows={rows}): {cap[:120]}")
