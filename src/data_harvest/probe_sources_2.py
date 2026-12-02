import urllib.request
import urllib.parse
import json
import subprocess

HEADERS = {"User-Agent": "Mozilla/5.0"}

def fetch_json(url, timeout=20):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", errors="ignore"))

print("=== 1. GITHUB API COAL DATASETS ===")
for q in ["gcv coal", "coal calorific value", "jharia coal", "indian coal gcv"]:
    try:
        data = fetch_json(f"https://api.github.com/search/repositories?q={urllib.parse.quote(q)}&per_page=8")
        print(f"[{q}] -> {data.get('total_count')}")
        for it in data.get("items", []):
            print(" ", it["full_name"], "| stars:", it["stargazers_count"], "|", (it.get("description") or "")[:70])
    except Exception as e:
        print("GH ERR", q, e)

print("\n=== 2. ZENODO API COAL DATASETS ===")
for q in ["coal proximate calorific", "Indian coal proximate", "Jharia coal"]:
    try:
        data = fetch_json(f"https://zenodo.org/api/records?q={urllib.parse.quote(q)}&size=8")
        hits = data.get("hits", {}).get("hits", [])
        print(f"Zenodo [{q}] -> {len(hits)} hits")
        for h in hits:
            files = [f.get("key") for f in h.get("files", [])]
            print(" ", h.get("id"), "|", h.get("metadata", {}).get("title", "")[:70], "| files:", files[:5])
    except Exception as e:
        print("ZENODO ERR", q, e)

print("\n=== 3. EUROPE PMC BROAD INDIAN COAL PROXIMATE + GCV ===")
queries = [
    '("Jharia" OR "Raniganj" OR "Singrauli" OR "Talcher" OR "Korba" OR "Bokaro" OR "Karanpura" OR "BCCL" OR "SCCL") AND ("proximate") AND ("calorific" OR "GCV" OR "HHV") AND OPEN_ACCESS:y',
    '("Indian coal" OR "Gondwana coal") AND ("Volatile matter") AND ("Fixed carbon") AND ("GCV" OR "calorific value") AND OPEN_ACCESS:y',
    '("proximate analysis") AND ("gross calorific value") AND ("ash" AND "moisture") AND OPEN_ACCESS:y'
]
for idx, eq in enumerate(queries):
    try:
        data = fetch_json(f"https://www.ebi.ac.uk/europepmc/webservices/rest/search?query={urllib.parse.quote(eq)}&format=json&pageSize=25")
        print(f"EPMC Q{idx+1}: hitCount={data.get('hitCount')}")
        for r in data.get("resultList", {}).get("result", [])[:15]:
            if r.get("pmcid"):
                print(" ", r.get("pmcid"), "|", r.get("pubYear"), "|", (r.get("title") or "")[:85])
    except Exception as e:
        print("EPMC ERR", idx, e)

print("\n=== 4. WINDOWS CURL CHECK ON BCCL & USGS HEADER ===")
for u in ["https://pubs.usgs.gov/of/2010/1196/data/WoCQI_v1_1.xls", "https://www.bcclweb.in/"]:
    res = subprocess.run(["curl.exe", "-sI", "-L", "--max-time", "15", u], capture_output=True, text=True)
    print("CURL", u, "rc=", res.returncode, "head=", res.stdout.strip().replace("\r", "").split("\n")[:5])
