import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd
import docx
import pdfplumber

FIG_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest/figshare")
FIG_DIR.mkdir(parents=True, exist_ok=True)

extra = [
    ("indian_mer_32200527.docx", "https://ndownloader.figshare.com/files/64332837"),
    ("indian_cyclone_7951163.docx", "https://ndownloader.figshare.com/files/14801438"),
    ("talcher_ib_30997680.docx", "https://ndownloader.figshare.com/files/60778992"),
    ("indian_gasif_30494059.pdf", "https://ndownloader.figshare.com/files/59190928"),
    ("indian_benef_32685588.pdf", "https://ndownloader.figshare.com/files/65587026"),
    ("gasif_27926005_1.xlsx", "https://ndownloader.figshare.com/files/50864698"),
    ("gasif_27926005_2.xlsx", "https://ndownloader.figshare.com/files/50864704"),
]

def dl(item):
    fn, u = item
    p = FIG_DIR / fn
    if not p.exists() or p.stat().st_size < 500:
        subprocess.run(["curl.exe", "-sL", "--connect-timeout", "5", "--max-time", "20", "-o", str(p), u], timeout=25)
    return fn, p.stat().st_size if p.exists() else 0

with ThreadPoolExecutor(max_workers=5) as ex:
    for fn, sz in ex.map(dl, extra):
        print(f"Downloaded {fn}: {sz} bytes", flush=True)

print("\n=== INSPECTING TABLES IN DOWNLOADED FILES ===", flush=True)
for p in sorted(FIG_DIR.glob("indian_*")) + sorted(FIG_DIR.glob("talcher_*")) + sorted(FIG_DIR.glob("gasif_*")):
    if p.name in ("indian_low_grade_si.pdf",):
        continue
    try:
        if p.suffix == ".docx":
            doc = docx.Document(str(p))
            print(f"\nDOCX {p.name}: tables={len(doc.tables)}")
            for ti, t in enumerate(doc.tables):
                txt = " ".join(c.text for r in t.rows[:4] for c in r.cells).lower()
                if any(k in txt for k in ["ash", "moist", "volatile", "gcv", "calorific", "mj/kg", "kcal"]):
                    print(f"  T{ti+1} (rows={len(t.rows)}):")
                    for r in t.rows[:5]:
                        print("   ", [c.text.strip().replace("\n", " ")[:22] for c in r.cells])
        elif p.suffix == ".xlsx":
            xl = pd.ExcelFile(p)
            print(f"\nXLSX {p.name}: sheets={xl.sheet_names}")
            for sh in xl.sheet_names:
                df = pd.read_excel(p, sheet_name=sh)
                print(f"  {sh} {df.shape}: {list(df.columns)[:12]}")
        elif p.suffix == ".pdf":
            with pdfplumber.open(str(p)) as pdf:
                print(f"\nPDF {p.name}: pages={len(pdf.pages)}")
                for pi, page in enumerate(pdf.pages[:8]):
                    txt = (page.extract_text() or "")
                    if any(k in txt.lower() for k in ["gcv", "calorific", "mj/kg", "kcal"]) and "ash" in txt.lower():
                        print(f"  Page {pi+1} match! Snippet: {txt[:220].replace(chr(10), ' ')}")
                        tabs = page.extract_tables()
                        for tab in tabs[:2]:
                            print("    Table rows:", len(tab), "hdr:", tab[:2])
    except Exception as e:
        print(f"ERR {p.name}: {e}")
