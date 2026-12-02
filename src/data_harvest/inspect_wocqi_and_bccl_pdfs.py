import subprocess
import urllib.parse
import json
import re
from pathlib import Path
import pandas as pd

RAW_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest")

print("=== 1. TRUE HEADERS IN WoCQI ===")
for fname, sheet in [("WoCQI_v1_1.xls", "WoCQI-version 1"), ("WoCQI_ADD_v1.xls", "POST-1990 related data"), ("WoCQI_ADD_v1.xls", "PRE-1990")]:
    df_raw = pd.read_excel(RAW_DIR / fname, sheet_name=sheet, header=None)
    print(f"\n--- {fname} | {sheet} ---")
    for r in range(6):
        vals = [str(x).replace("\n", " ")[:25] for x in df_raw.iloc[r, :15].values]
        print(f"  row {r}: {vals}")
    # Header is typically row 1 where col 0 is Sample ID / Country
    for r in range(1, 5):
        row_vals = [str(x).strip() for x in df_raw.iloc[r].values]
        if any("COUNTRY" == v.upper() for v in row_vals):
            print(f"  FOUND HEADER AT ROW {r}!")
            df = pd.read_excel(RAW_DIR / fname, sheet_name=sheet, header=r)
            df.columns = [str(c).replace("\n", " ").strip() for c in df.columns]
            cc = [c for c in df.columns if c.upper() == "COUNTRY"][0]
            ind = df[df[cc].astype(str).str.contains("India", case=False, na=False)]
            print(f"  Total rows={len(df)}, India rows={len(ind)}")
            if len(ind) > 0:
                print("  Countries top 10:", df[cc].value_counts().head(10).to_dict())
                show_c = [c for c in df.columns if any(k in c.lower() for k in ["country", "province", "basin", "coalfield", "seam", "moist", "ash", "volat", "fixed", "btu", "calor", "mj", "basis"])]
                print("  Matching cols:", show_c)
                print(ind[show_c[:12]].head(5).to_string())
            else:
                print("  Countries top 15:", df[cc].value_counts().head(15).to_dict())
            break

print("\n=== 2. CHECK BCCL / MCL / CCL / ECL SITEMAPS OR GRADE PAGES ===")
for u in [
    "https://www.bcclweb.in/wp-sitemap.xml",
    "https://www.bcclweb.in/?s=grade+notification",
    "https://archive.bcclweb.in/?page_id=8406",
    "http://www.centralcoalfields.in/",
    "http://www.mahanadicoal.in/Welcome.php",
]:
    res = subprocess.run(["curl.exe", "-sL", "--max-time", "15", u], capture_output=True, text=True, errors="ignore")
    pdfs = sorted(set(re.findall(r'https?://[^\s"\'<>]+\.pdf', res.stdout, re.I)))
    suburls = sorted(set(re.findall(r'https?://[^\s"\'<>]*(?:grade|qual|coal|seam|sitemap)[^\s"\'<>]*', res.stdout, re.I)))
    print(f"URL {u} -> len={len(res.stdout)}, pdfs={len(pdfs)}, suburls={len(suburls)}")
    for p in pdfs[:10]:
        print("  PDF:", p)
    for s in suburls[:10]:
        if not s.endswith((".css", ".js", ".png", ".jpg")):
            print("  SUB:", s)
