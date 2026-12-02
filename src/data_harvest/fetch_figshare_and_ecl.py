import subprocess
import json
import re
from pathlib import Path
import pandas as pd
import docx

RAW_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest")
FIG_DIR = RAW_DIR / "figshare"
FIG_DIR.mkdir(parents=True, exist_ok=True)

files_to_get = [
    ("gfen_2026_indian_coal_sm.docx", "https://ndownloader.figshare.com/files/67208675"),
    ("figshare_33095264_supporting.xlsx", "https://ndownloader.figshare.com/files/70042161"),
    ("figshare_32896430_dataset.xlsx", "https://ndownloader.figshare.com/files/66294773"),
    ("indian_low_grade_si.pdf", "https://ndownloader.figshare.com/files/10272582"),
]

for fname, url in files_to_get:
    out = FIG_DIR / fname
    if not out.exists() or out.stat().st_size < 1000:
        print(f"Downloading {fname}...", flush=True)
        subprocess.run(["curl.exe", "-sL", "--max-time", "30", "-o", str(out), url], check=True)
    print(f"  {fname}: {out.stat().st_size} bytes", flush=True)

print("\n=== INSPECT XLSX FILES ===", flush=True)
for fname in ["figshare_33095264_supporting.xlsx", "figshare_32896430_dataset.xlsx"]:
    p = FIG_DIR / fname
    xl = pd.ExcelFile(p)
    print(f"{fname} sheets: {xl.sheet_names}")
    for sh in xl.sheet_names:
        df = pd.read_excel(p, sheet_name=sh)
        print(f"  Sheet '{sh}': shape={df.shape}, cols={list(df.columns)}")
        print(df.head(5).to_string())

print("\n=== INSPECT GFEN 2026 INDIAN COAL DOCX ===", flush=True)
doc = docx.Document(str(FIG_DIR / "gfen_2026_indian_coal_sm.docx"))
print(f"Paragraphs: {len(doc.paragraphs)}, Tables: {len(doc.tables)}")
for p in doc.paragraphs[:15]:
    if p.text.strip():
        print("  P:", p.text.strip()[:120])
for ti, t in enumerate(doc.tables):
    print(f"  Table {ti+1}: rows={len(t.rows)}, cols={len(t.columns)}")
    for r in t.rows[:8]:
        print("   ", [c.text.strip().replace("\n", " ")[:25] for c in r.cells])

print("\n=== INSPECT ECL QUALITY CONTROL DOCS PAGE ===", flush=True)
res = subprocess.run(["curl.exe", "-sL", "--max-time", "15", "https://www.easterncoalfields.in/ip/quality-control-docs"], capture_output=True, text=True, errors="ignore")
pdfs = sorted(set(re.findall(r'https?://[^\s"\'<>]+\.pdf', res.stdout, re.I)))
print("ECL quality-control-docs len=", len(res.stdout), "PDFs=", len(pdfs))
for p in pdfs[:20]:
    print("  ECL PDF:", p)
# Check relative pdf paths too
rel_pdfs = sorted(set(re.findall(r'href=["\']([^"\']+\.pdf)["\']', res.stdout, re.I)))
for p in rel_pdfs[:20]:
    print("  ECL REL PDF:", p)

print("\n=== MORE FIGSHARE QUERIES ===", flush=True)
for q in ["proximate analysis gross calorific value", "Indian coal quality", "calorific value coal proximate", "Gondwana coal proximate"]:
    res = subprocess.run(
        ["curl.exe", "-sL", "--max-time", "12", "-X", "POST", "-H", "Content-Type: application/json",
         "-d", json.dumps({"search_for": q, "page_size": 15}), "https://api.figshare.com/v2/articles/search"],
        capture_output=True, text=True, errors="ignore", timeout=15
    )
    try:
        items = json.loads(res.stdout)
        for it in items:
            t = (it.get("title") or "").replace("\n", " ")
            if any(k in t.lower() for k in ["coal", "gcv", "calorific", "proximate", "india", "jharia", "raniganj", "talcher"]):
                print(f"  FS [{it.get('id')}]: {t[:85]}")
    except: pass
