import subprocess
import urllib.parse
import json
import re
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

RAW_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest")
EPMC_DIR = RAW_DIR / "epmc_xml"
EPMC_DIR.mkdir(parents=True, exist_ok=True)
PDF_DIR = RAW_DIR / "indian_pdfs"
PDF_DIR.mkdir(parents=True, exist_ok=True)

def curl_get(url, max_sec=12):
    try:
        res = subprocess.run(
            ["curl.exe", "-sL", "--connect-timeout", "5", "--max-time", str(max_sec), "-A", "Mozilla/5.0", url],
            capture_output=True, text=True, errors="ignore", timeout=max_sec + 3
        )
        return res.stdout
    except Exception:
        return ""

queries = [
    '"proximate analysis" "gross calorific value" "coal" OPEN_ACCESS:y',
    '"Jharia" "proximate" "calorific" OPEN_ACCESS:y',
    '"Raniganj" "proximate" "calorific" OPEN_ACCESS:y',
    '"Indian coal" "Ash" "Volatile matter" "GCV" OPEN_ACCESS:y',
    '"Indian coal" "calorific value" "Fixed carbon" OPEN_ACCESS:y',
    '"Gondwana" "coal" "calorific value" OPEN_ACCESS:y',
    '"bituminous coal" "proximate analysis" "calorific value" OPEN_ACCESS:y',
    '"coking coal" "India" "proximate" OPEN_ACCESS:y',
]

candidate_pmcids = set(p.stem for p in EPMC_DIR.glob("*.xml"))
print(f"Starting with {len(candidate_pmcids)} cached XMLs...", flush=True)

for q in queries:
    u = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={urllib.parse.quote(q)}&format=json&resultType=lite&pageSize=80"
    out = curl_get(u, max_sec=18)
    try:
        data = json.loads(out)
        hits = [r.get("pmcid") for r in data.get("resultList", {}).get("result", []) if r.get("pmcid")]
        candidate_pmcids.update(hits)
        print(f"EPMC [{q[:48]}] hits={data.get('hitCount')} got={len(hits)}", flush=True)
    except Exception as e:
        print(f"EPMC [{q[:48]}] err={e}", flush=True)

to_fetch = sorted(p for p in candidate_pmcids if not (EPMC_DIR / f"{p}.xml").exists())
print(f"Total candidate PMCIDs: {len(candidate_pmcids)}, downloading {len(to_fetch)} new XMLs...", flush=True)

def download_xml(pmcid):
    out = curl_get(f"https://www.ebi.ac.uk/europepmc/webservices/rest/{pmcid}/fullTextXML", max_sec=15)
    if "<article" in out and "<table-wrap" in out:
        (EPMC_DIR / f"{pmcid}.xml").write_text(out, encoding="utf-8", errors="ignore")
        return pmcid, True
    elif "<article" in out:
        (EPMC_DIR / f"{pmcid}.xml").write_text(out, encoding="utf-8", errors="ignore")
        return pmcid, False
    return pmcid, None

with ThreadPoolExecutor(max_workers=6) as ex:
    futs = [ex.submit(download_xml, p) for p in to_fetch]
    done = 0
    for f in as_completed(futs):
        done += 1
        if done % 25 == 0 or done == len(futs):
            print(f"  XML fetch progress: {done}/{len(futs)}", flush=True)

print("\n=== SCANNING ALL CACHED XMLs FOR PROXIMATE + GCV TABLES ===", flush=True)
matched_papers = []
for f in sorted(EPMC_DIR.glob("*.xml")):
    txt = f.read_text(encoding="utf-8", errors="ignore")
    tables = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", txt, re.S)
    title = re.sub(r"<[^>]+>", "", "".join(re.findall(r"<article-title>(.*?)</article-title>", txt, re.S)[:1])).strip()
    is_ind = any(k in txt.lower() for k in ["india", "jharia", "dhanbad", "raniganj", "talcher", "korba", "singrauli", "bokaro", "bccl", "cimfr", "gondwana", "sccl", "mcl", "secl", "ccl"])
    for ti, t in enumerate(tables):
        tl = t.lower()
        has_ash = "ash" in tl
        has_vm_m = ("moist" in tl or ">m<" in tl) and ("volatil" in tl or ">vm<" in tl)
        has_gcv = any(k in tl for k in ["calorific", "gcv", "hhv", "mj/kg", "kcal", "btu/lb", "mj kg"])
        nrows = t.count("<tr")
        if has_ash and has_vm_m and has_gcv and nrows >= 4:
            cap = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", "".join(re.findall(r"<caption>(.*?)</caption>", t, re.S)))).strip()
            matched_papers.append((f.stem, is_ind, ti + 1, nrows, cap[:80], title[:65]))

print(f"Found {len(matched_papers)} candidate proximate+GCV tables across XMLs:")
for pmcid, is_ind, ti, nrows, cap, title in matched_papers:
    print(f"  {pmcid} | Ind={str(is_ind):5s} | T{ti} (rows={nrows:2d}) | {cap} | {title}")

print("\n=== CHECKING HTTPS CIL SUBSIDIARIES & FIGSHARE ===", flush=True)
for u in [
    "https://www.mahanadicoal.in/OurBusiness/our_business.php",
    "https://www.mahanadicoal.in/Quality/quality_of_coal.php",
    "https://www.centralcoalfields.in/ind/coal_quality.php",
    "https://www.easterncoalfields.in/",
    "https://www.secl-cil.in/",
    "https://doi.org/10.1021/acsomega.1c05296.s001",
]:
    out = curl_get(u, max_sec=12)
    pdfs = sorted(set(re.findall(r'https?://[^\s"\'<>]+\.pdf', out, re.I)))
    xlsx = sorted(set(re.findall(r'https?://[^\s"\'<>]+\.(?:xlsx|xls|csv)', out, re.I)))
    print(f"URL {u} -> len={len(out)}, pdfs={len(pdfs)}, xlsx/csv={len(xlsx)}")
    for p in pdfs[:8]:
        print("  PDF:", p)
    for x in xlsx[:8]:
        print("  XLS:", x)
