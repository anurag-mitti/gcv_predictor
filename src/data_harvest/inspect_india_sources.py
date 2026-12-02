import subprocess
import urllib.request
import urllib.parse
import json
import re
from pathlib import Path
import pandas as pd
import xml.etree.ElementTree as ET

RAW_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest")

print("=== 1. ALL INDIA COAL BASINS IN WoCQI_v1_1.xls ===")
df = pd.read_excel(RAW_DIR / "WoCQI_v1_1.xls", sheet_name="WoCQI-version 1", header=1)
df.columns = [str(c).replace("\n", " ").strip() for c in df.columns]
ind = df[df["COUNTRY"].astype(str).str.contains("India", case=False, na=False)].copy()
print("India total rows:", len(ind))
print("Basins:", ind["COAL BASIN OR FIELD PER SUBMITTER"].value_counts(dropna=False).to_dict())
print("States:", ind["PROVINCE/STATE PER SUBMITTER"].value_counts(dropna=False).to_dict())
cols_check = [
    "COAL BASIN OR FIELD PER SUBMITTER",
    "LAB2 TOTAL MOISTURE IN %",
    "LAB2 RESIDUAL MOISTURE IN %",
    "LAB2 EQUILIBRIUM MOISTURE IN %",
    "LAB2 ASH YIELD IN   % ON AS-RECEIVED BASIS",
    "LAB2 VOLATILE MATTER IN  % ON AS-RECEIVED BASIS",
    "LAB2 FIXED CARBON IN  % ON AS-RECEIVED BASIS",
    "LAB2 CALORIFIC VALUE IN Btu PER lb ON AS-RECEIVED BASIS",
    "CALORIFIC VALUE IN MJ PER kg  ON AS-RECEIVED BASIS",
]
for c in cols_check[1:]:
    ind[c] = pd.to_numeric(ind[c], errors="coerce")
print("Non-null counts for India rows:")
print(ind[cols_check[1:]].notna().sum().to_dict())
valid_ind = ind.dropna(subset=["LAB2 ASH YIELD IN   % ON AS-RECEIVED BASIS", "CALORIFIC VALUE IN MJ PER kg  ON AS-RECEIVED BASIS"])
print("India rows with Ash + MJ/kg:", len(valid_ind))
print(valid_ind[cols_check].head(10).to_string())

print("\n=== 2. EXTRACT TABLES FROM PMC12623970 ===")
url = "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC12623970/fullTextXML"
res = subprocess.run(["curl.exe", "-sL", "--max-time", "30", url], capture_output=True, text=True, errors="ignore")
tables = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", res.stdout, re.S)
for ti, t in enumerate(tables):
    if ti in (0, 1, 3, 4):
        print(f"\n--- PMC12623970 Table {ti+1} ---")
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)
        for r in rows[:15]:
            cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
            print(" ", cells)

print("\n=== 3. FAST EUROPE PMC SEARCHES FOR INDIAN / COAL PROXIMATE TABLES ===")
for q in [
    '"Jharia" "calorific value" OPEN_ACCESS:y',
    '"Raniganj" "proximate" OPEN_ACCESS:y',
    '"Indian coal" "proximate analysis" "GCV" OPEN_ACCESS:y',
    '"Talcher" "proximate" OPEN_ACCESS:y',
    '"Singrauli" "proximate" "calorific" OPEN_ACCESS:y',
]:
    try:
        u = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={urllib.parse.quote(q)}&format=json&resultType=lite&pageSize=25"
        out = subprocess.run(["curl.exe", "-sL", "--max-time", "25", u], capture_output=True, text=True, errors="ignore").stdout
        data = json.loads(out)
        pmcids = [r.get("pmcid") for r in data.get("resultList", {}).get("result", []) if r.get("pmcid")]
        print(f"Query {q} -> hits={data.get('hitCount')}, pmcids={pmcids[:12]}")
    except Exception as e:
        print("EPMC fast err:", q, e)

print("\n=== 4. ARCHIVE.BCCLWEB.IN MENU LINKS ===")
res_b = subprocess.run(["curl.exe", "-sL", "--max-time", "20", "https://archive.bcclweb.in/?page_id=8406"], capture_output=True, text=True, errors="ignore")
for href, label in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', res_b.stdout, re.I | re.S):
    cl = re.sub(r'<[^>]+>', '', label).strip()
    if any(k in cl.lower() or k in href.lower() for k in ["grade", "qual", "seam", "coal", "coking", "washery", "gcv"]):
        if "archive.bcclweb.in" in href or href.endswith(".pdf"):
            print(" ", cl[:50], "->", href)
