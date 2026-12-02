import subprocess
import urllib.parse
import json
import re
from pathlib import Path
import docx
import pdfplumber

FIG_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest/figshare")
EPMC_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest/epmc_xml")

# 1. Dump ALL rows of PMC12623970 Table 2
print("=== 1. FULL PMC12623970 TABLE 2 ===")
t2_xml = EPMC_DIR / "PMC12623970.xml"
txt = t2_xml.read_text(encoding="utf-8", errors="ignore")
tables = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", txt, re.S)
t2 = tables[1]
for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t2, re.S):
    cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
    print(" ", cells)

# 2. Check PMC12318060 & other XMLs for where sample originates + any other tables
for pmcid in ["PMC12318060", "PMC10776611", "PMC12956303"]:
    f = EPMC_DIR / f"{pmcid}.xml"
    if f.exists():
        x = f.read_text(encoding="utf-8", errors="ignore")
        title = re.sub(r"<[^>]+>", "", "".join(re.findall(r"<article-title>(.*?)</article-title>", x, re.S)[:1])).strip()
        abs_txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", "".join(re.findall(r"<abstract[^>]*>(.*?)</abstract>", x, re.S)[:1]))).strip()
        print(f"\n[{pmcid}] {title}")
        print("  Abs:", abs_txt[:260])

# 3. Search Figshare for Mondal / Jharia / Indian coking coal / Bokaro / Raniganj / coal preparation
print("\n=== 2. FIGSHARE MORE JHARIA / COKING SEARCHES ===", flush=True)
for q in ["Mondal Jharia", "Gondwana coal India", "Jharia coking", "Bokaro coal", "Karanpura coal", "Mahanadi coal"]:
    res = subprocess.run(
        ["curl.exe", "-sL", "--max-time", "10", "-X", "POST", "-H", "Content-Type: application/json",
         "-d", json.dumps({"search_for": q, "page_size": 10}), "https://api.figshare.com/v2/articles/search"],
        capture_output=True, text=True, errors="ignore"
    )
    try:
        for it in json.loads(res.stdout):
            t = (it.get("title") or "").replace("\n", " ")
            if any(k in t.lower() for k in ["coal", "gcv", "jharia", "raniganj", "bokaro", "karanpura", "coking", "calorific"]):
                print(f"  FS [{it.get('id')}]: {t[:85]}")
    except: pass

# 4. Check talcher_ib_30997680.docx & indian_gasif_30494059.pdf tables
print("\n=== 3. TALCHER & GASIF EXTRAS ===", flush=True)
doc_t = docx.Document(str(FIG_DIR / "talcher_ib_30997680.docx"))
for ti, t in enumerate(doc_t.tables):
    print(f"Talcher T{ti+1} rows={len(t.rows)}: {[c.text.strip().replace(chr(10),' ')[:22] for c in t.rows[0].cells]}")
    if len(t.rows) > 1:
        print("  r1:", [c.text.strip().replace(chr(10), ' ')[:22] for c in t.rows[1].cells])

with pdfplumber.open(str(FIG_DIR / "indian_gasif_30494059.pdf")) as pdf:
    for pi, pg in enumerate(pdf.pages):
        pt = (pg.extract_text() or "").lower()
        if "proximate" in pt or "calorific" in pt or "gcv" in pt or "hhv" in pt:
            print(f"indian_gasif P{pi+1} mentions proximate/calorific! Tables: {len(pg.extract_tables())}")
            for tb in pg.extract_tables():
                for r in tb[:6]:
                    print("   ", r)

# 5. Check indian_cyclone_7951163.docx T1 completely
doc_c = docx.Document(str(FIG_DIR / "indian_cyclone_7951163.docx"))
print("\nindian_cyclone T1 full:")
for r in doc_c.tables[0].rows:
    print(" ", [c.text.strip() for c in r.cells])
