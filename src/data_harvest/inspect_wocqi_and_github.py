import os
import json
import urllib.request
import urllib.parse
import subprocess
from pathlib import Path
import re

RAW_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest")
RAW_DIR.mkdir(parents=True, exist_ok=True)
HEADERS = {"User-Agent": "Mozilla/5.0"}

# 1. Download USGS WoCQI Excel files if missing
for fname, url in [
    ("WoCQI_v1_1.xls", "https://pubs.usgs.gov/of/2010/1196/data/WoCQI_v1_1.xls"),
    ("WoCQI_ADD_v1.xls", "https://pubs.usgs.gov/of/2010/1196/data/WoCQI_ADD_v1.xls"),
]:
    out = RAW_DIR / fname
    if not out.exists() or out.stat().st_size < 1000:
        print(f"Downloading {url} -> {out}")
        subprocess.run(["curl.exe", "-sL", "-o", str(out), url], check=True)
    print(f"File {fname}: {out.stat().st_size} bytes")

# 2. Check GitHub repos for csv / xlsx files
repos = [
    "SirTNT/A-study-on-implementation-of-Multivariate-LSTM-in-estimation-of-Gross-Calorific-Value-of-coals",
    "iyervk/coal_gcv_ml",
    "KTVenkatesh/coal-gcv-prediction",
    "SrimathiMeenakshi/COAL-GCV-PREDICTION-USING-EMPIRICAL-EQUATION-AND-ANN",
    "FatimaArshad2345/gcv-prediction-using-ml",
    "mmsaleem3737/gcv-predictor",
    "kumaraman2017/GCV_Prediction",
    "zoe2839/GCV-Predictive-Model",
    "yuoyuchao/coal-calorific-value-prediction-codes",
]
print("\n=== GITHUB REPO TREES ===")
for repo in repos:
    try:
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}", headers=HEADERS)
        info = json.loads(urllib.request.urlopen(req, timeout=15).read().decode())
        branch = info.get("default_branch", "main")
        treq = urllib.request.Request(f"https://api.github.com/repos/{repo}/git/trees/{branch}?recursive=1", headers=HEADERS)
        tree = json.loads(urllib.request.urlopen(treq, timeout=15).read().decode()).get("tree", [])
        data_files = [t["path"] for t in tree if t["path"].lower().endswith((".csv", ".xlsx", ".xls", ".txt", ".json", ".py", ".ipynb"))]
        print(f"{repo} ({branch}): {data_files[:15]}")
    except Exception as e:
        print(f"{repo} ERR: {e}")

# 3. Inspect BCCL Grade Notification URLs via curl
print("\n=== BCCL PAGES & PDF LINKS ===")
for page in ["https://www.bcclweb.in/", "https://www.bcclweb.in/?page_id=2953", "https://www.bcclweb.in/?page_id=1497", "https://www.bcclweb.in/wp-content/uploads/"]:
    res = subprocess.run(["curl.exe", "-sL", "--max-time", "15", page], capture_output=True, text=True, errors="ignore")
    html = res.stdout
    pdfs = sorted(set(re.findall(r'https?://[^\s"\'<>]+\.pdf', html, re.I)))
    grade_links = sorted(set(re.findall(r'href=["\']([^"\']*(?:grade|qual|seam|coking|gcv)[^"\']*)["\']', html, re.I)))
    print(f"Page {page}: len={len(html)}, pdfs={len(pdfs)}, grade_links={len(grade_links)}")
    for l in grade_links[:15]:
        print("  GRADE:", l)
    for p in pdfs[:15]:
        if any(k in p.lower() for k in ["grade", "qual", "seam", "coal", "coking", "gcv"]):
            print("  PDF:", p)
