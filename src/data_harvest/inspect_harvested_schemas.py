import os
import json
import urllib.request
import urllib.parse
import subprocess
import re
import pandas as pd
from pathlib import Path

RAW_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest")
RAW_DIR.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0"}

# 1. Inspect WoCQI sheets & India counts
for fname in ["WoCQI_v1_1.xls", "WoCQI_ADD_v1.xls"]:
    p = RAW_DIR / fname
    xl = pd.ExcelFile(p)
    print(f"=== {fname} sheets: {xl.sheet_names} ===")
    for sh in xl.sheet_names:
        df = xl.parse(sh)
        print(f"  Sheet '{sh}' shape={df.shape}, cols={list(df.columns)[:25]}")
        # Look for Country column
        for c in df.columns:
            if any(k in str(c).lower() for k in ["countr", "nation", "basin", "field", "state"]):
                vals = df[c].astype(str)
                ind_hits = vals[vals.str.contains("india|jharia|raniganj|gondwana|bokaro|talcher|korba|singrauli", case=False, na=False)]
                if len(ind_hits) > 0:
                    print(f"    Col '{c}' India/Indian-basin hits: {len(ind_hits)} -> {ind_hits.value_counts().head(10).to_dict()}")

# 2. Download GitHub raw datasets
gh_files = [
    ("SirTNT_coal_gcv.csv", "https://raw.githubusercontent.com/SirTNT/A-study-on-implementation-of-Multivariate-LSTM-in-estimation-of-Gross-Calorific-Value-of-coals/main/LSTM%20GCV%20-%20Sheet1.csv"),
    ("kumaraman_coal_all.csv", "https://raw.githubusercontent.com/kumaraman2017/GCV_Prediction/master/data/raw/coal_all.csv"),
    ("kumaraman_coal_clean.csv", "https://raw.githubusercontent.com/kumaraman2017/GCV_Prediction/master/data/processed/coal_clean.csv"),
    ("yuoyuchao_sample_exp.xlsx", "https://raw.githubusercontent.com/yuoyuchao/coal-calorific-value-prediction-codes/main/coal_sample_exp.xlsx"),
    ("yuoyuchao_sample_lit.xlsx", "https://raw.githubusercontent.com/yuoyuchao/coal-calorific-value-prediction-codes/main/coal_sample_lit.xlsx"),
    ("yuoyuchao_database_USA.xlsx", "https://raw.githubusercontent.com/yuoyuchao/coal-calorific-value-prediction-codes/main/database_USA.xlsx"),
]
print("\n=== GITHUB DATASETS ===")
for local_name, url in gh_files:
    out = RAW_DIR / local_name
    try:
        subprocess.run(["curl.exe", "-sL", "--max-time", "25", "-o", str(out), url], check=True)
        if out.suffix == ".csv":
            df = pd.read_csv(out)
        else:
            df = pd.read_excel(out)
        print(f"  {local_name}: shape={df.shape}, cols={list(df.columns)}")
        print("   head(2):", df.head(2).to_dict(orient="records"))
    except Exception as e:
        print(f"  {local_name} ERR: {e}")

# 3. Inspect BCCL WP menu links inside ?page_id=2953 for Grade Notification pages
print("\n=== BCCL WP MENU LINKS ===")
res = subprocess.run(["curl.exe", "-sL", "--max-time", "20", "https://www.bcclweb.in/?page_id=2953"], capture_output=True, text=True, errors="ignore")
for href, label in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', res.stdout, re.I | re.S):
    clean_lbl = re.sub(r'<[^>]+>', '', label).strip()
    if any(k in clean_lbl.lower() or k in href.lower() for k in ["grade", "qual", "coking", "seam", "coal", "marketing", "sales"]):
        print(f"  {clean_lbl[:50]} -> {href}")
