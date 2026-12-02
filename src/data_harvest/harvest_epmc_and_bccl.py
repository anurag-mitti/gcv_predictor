import subprocess
import urllib.parse
import json
import re
from pathlib import Path

RAW_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest")
EPMC_DIR = RAW_DIR / "epmc_xml"
EPMC_DIR.mkdir(parents=True, exist_ok=True)

# 1. Search Europe PMC with broader queries for coal + proximate + calorific value
queries = [
    '"proximate analysis" "gross calorific value" "coal" OPEN_ACCESS:y',
    '"Jharia" "proximate" OPEN_ACCESS:y',
    '"Bokaro" "proximate" "coal" OPEN_ACCESS:y',
    '"Korba" "proximate" "coal" OPEN_ACCESS:y',
    '"Gondwana" "proximate" "calorific" OPEN_ACCESS:y',
    '"Indian coal" "calorific value" OPEN_ACCESS:y',
    '"Dhanbad" "coal" "calorific" OPEN_ACCESS:y',
    '"BCCL" OR "CCL" OR "SECL" OR "MCL" "coal" "calorific" OPEN_ACCESS:y',
]

all_pmcids = set([
    "PMC12623970", "PMC11375695", "PMC10776611", "PMC12285592", "PMC12281055",
    "PMC11513508", "PMC9922934", "PMC12290628", "PMC8358968", "PMC10468964",
    "PMC9753176", "PMC9085830", "PMC9821938", "PMC8714179", "PMC8756811",
    "PMC10586296", "PMC7114141", "PMC5104721", "PMC12012152"
])

print("=== 1. QUERYING EUROPE PMC ===")
for q in queries:
    u = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={urllib.parse.quote(q)}&format=json&resultType=lite&pageSize=40"
    out = subprocess.run(["curl.exe", "-sL", "--max-time", "25", u], capture_output=True, text=True, errors="ignore").stdout
    try:
        data = json.loads(out)
        hits = [r.get("pmcid") for r in data.get("resultList", {}).get("result", []) if r.get("pmcid")]
        all_pmcids.update(hits)
        print(f"  {q[:50]:50s} -> hits={data.get('hitCount')}, fetched={len(hits)}")
    except Exception as e:
        print(f"  {q[:50]:50s} ERR: {e}")

print(f"Total unique candidate PMCIDs: {len(all_pmcids)}")

# 2. Fetch fullTextXML for each PMCID and check for tables with proximate + calorific columns
useful_tables = 0
for pmcid in sorted(all_pmcids):
    xml_path = EPMC_DIR / f"{pmcid}.xml"
    if not xml_path.exists():
        u = f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML"
        res = subprocess.run(["curl.exe", "-sL", "--max-time", "25", u], capture_output=True, text=True, errors="ignore")
        if "<article" in res.stdout:
            xml_path.write_text(res.stdout, encoding="utf-8", errors="ignore")
    if not xml_path.exists():
        continue
    xml_txt = xml_path.read_text(encoding="utf-8", errors="ignore")
    tables = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", xml_txt, re.S)
    title = re.sub(r"<[^>]+>", "", "".join(re.findall(r"<article-title>(.*?)</article-title>", xml_txt, re.S)[:1])).strip()
    matched = []
    for ti, t in enumerate(tables):
        tl = t.lower()
        has_ash = "ash" in tl
        has_moist = "moist" in tl or " m " in tl
        has_vm = "volatile" in tl or "vm" in tl
        has_gcv = any(k in tl for k in ["calorific", "gcv", "hhv", "mj/kg", "kcal", "btu"])
        nrows = t.count("<tr")
        if has_ash and (has_moist or has_vm) and has_gcv and nrows >= 4:
            cap = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", "".join(re.findall(r"<caption>(.*?)</caption>", t, re.S)))).strip()
            matched.append((ti + 1, nrows, cap[:90]))
    if matched:
        useful_tables += len(matched)
        is_ind = any(k in xml_txt.lower() for k in ["india", "jharia", "dhanbad", "raniganj", "talcher", "korba", "singrauli", "bccl", "cimfr", "gondwana"])
        print(f"  [{pmcid}] India={is_ind} | {title[:70]} -> {matched}")

print(f"Total matched proximate+GCV tables across XMLs: {useful_tables}")

# 3. Check archive.bcclweb.in search for grade & washery
print("\n=== 2. ARCHIVE.BCCLWEB.IN SEARCH ===")
for u in ["https://archive.bcclweb.in/?s=grade+notification", "https://archive.bcclweb.in/?page_id=3967"]:
    res = subprocess.run(["curl.exe", "-sL", "--max-time", "20", u], capture_output=True, text=True, errors="ignore")
    pdfs = sorted(set(re.findall(r'https?://[^\s"\'<>]+\.pdf', res.stdout, re.I)))
    print(u, "pdfs=", len(pdfs))
    for p in pdfs[:20]:
        print("  PDF:", p)
