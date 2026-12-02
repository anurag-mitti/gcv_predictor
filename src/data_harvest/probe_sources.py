import urllib.request
import urllib.parse
import json
import re

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; ResearchDataHarvester/1.0)"}

def fetch_text(url, timeout=20):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="ignore")

print("=== 1. USGS OFR 2010-1196 ===")
try:
    html = fetch_text("https://pubs.usgs.gov/of/2010/1196/")
    links = re.findall(r'href=["\']([^"\']+\.(?:csv|zip|xls|xlsx|pdf|txt|mdb|accdb))["\']', html, re.I)
    for l in sorted(set(links))[:30]:
        print(" ", urllib.parse.urljoin("https://pubs.usgs.gov/of/2010/1196/", l))
except Exception as e:
    print("USGS ERR:", e)

print("\n=== 2. BCCLWEB.IN ===")
for sub in ["https://www.bcclweb.in/", "https://www.bcclweb.in/?page_id=2953", "https://www.bcclweb.in/?page_id=1497"]:
    try:
        html = fetch_text(sub)
        links = re.findall(r'href=["\']([^"\']*(?:grade|qual|seam|coal|coking|gcv)[^"\']*\.pdf)["\']', html, re.I)
        print("URL:", sub, "PDFs:", len(links))
        for l in sorted(set(links))[:20]:
            print(" ", l)
        # Also look for grade notification page links
        pages = re.findall(r'href=["\']([^"\']+)["\'][^>]*>([^<]*(?:Grade|Quality|Seam|Notification)[^<]*)<', html, re.I)
        for href, txt in pages[:15]:
            print("  PAGE:", txt.strip(), "->", href)
    except Exception as e:
        print("BCCL ERR:", sub, e)

print("\n=== 3. GITHUB COAL REPOS / CSVs ===")
for q in ["heyuli301", "coal_all.csv", "coal+calorific+value+proximate"]:
    try:
        url = f"https://api.github.com/search/repositories?q={urllib.parse.quote(q)}&per_page=10"
        data = json.loads(fetch_text(url))
        print(f"Query [{q}] total={data.get('total_count')}")
        for it in data.get("items", [])[:6]:
            print(" ", it["full_name"], "|", it["default_branch"], "|", (it.get("description") or "")[:80])
    except Exception as e:
        print("GH ERR:", q, e)

print("\n=== 4. EUROPE PMC OPEN ACCESS INDIAN COAL PAPERS ===")
try:
    epmc_q = urllib.parse.quote('("Jharia" OR "Raniganj" OR "Indian coal" OR "Gondwana" OR "Talcher" OR "Korba" OR "Singrauli") AND ("proximate analysis") AND ("calorific value" OR "GCV") AND OPEN_ACCESS:y')
    url = f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={epmc_q}&format=json&pageSize=25"
    data = json.loads(fetch_text(url))
    print("Hit count:", data.get("hitCount"))
    for res in data.get("resultList", {}).get("result", [])[:20]:
        pmcid = res.get("pmcid")
        if pmcid:
            print(" ", pmcid, "|", res.get("pubYear"), "|", res.get("journalTitle"), "|", (res.get("title") or "")[:90])
except Exception as e:
    print("EPMC ERR:", e)
