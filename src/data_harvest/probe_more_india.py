import subprocess
import urllib.parse
import json
import re
from pathlib import Path

def curl_get(url, max_sec=15):
    try:
        res = subprocess.run(
            ["curl.exe", "-sL", "--connect-timeout", "5", "--max-time", str(max_sec), "-A", "Mozilla/5.0", url],
            capture_output=True, text=True, errors="ignore", timeout=max_sec + 3
        )
        return res.stdout
    except Exception:
        return ""

print("=== 1. FIGSHARE API FOR COAL PROXIMATE / GCV DATASETS ===", flush=True)
for q in ["coal proximate calorific", "Indian coal proximate", "Jharia coal", "coal GCV"]:
    req = urllib.parse.quote(json.dumps({"search_for": q, "page_size": 10}))
    # Use POST via curl to figshare search API
    res = subprocess.run(
        ["curl.exe", "-sL", "--max-time", "12", "-X", "POST", "-H", "Content-Type: application/json",
         "-d", json.dumps({"search_for": q, "page_size": 10}), "https://api.figshare.com/v2/articles/search"],
        capture_output=True, text=True, errors="ignore", timeout=15
    )
    try:
        items = json.loads(res.stdout)
        print(f"Figshare [{q}]: {len(items)} hits")
        for it in items[:6]:
            print(" ", it.get("id"), "|", (it.get("title") or "")[:80], "|", it.get("url_public_html"))
    except Exception as e:
        print("Figshare err:", q, e)

print("\n=== 2. EASTERN COALFIELDS LINKS ===", flush=True)
ecl_html = curl_get("https://www.easterncoalfields.in/", 15)
for href, lbl in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', ecl_html, re.I | re.S):
    cl = re.sub(r'<[^>]+>', '', lbl).strip()
    if any(k in (cl + href).lower() for k in ["grade", "qual", "coal", "gcv", "seam", "sales", "marketing"]):
        print("  ECL:", cl[:45], "->", href)

print("\n=== 3. INSPECT MATCHED EUROPE PMC TABLES ===", flush=True)
epmc_dir = Path("A:/DEV/projectz/coal-v2/data/raw_harvest/epmc_xml")
for pmcid, t_idx in [("PMC12623970", 2), ("PMC12318060", 1), ("PMC10507629", 2), ("PMC11605091", 3), ("PMC12956303", 1), ("PMC12388832", 1), ("PMC11407999", 1)]:
    f = epmc_dir / f"{pmcid}.xml"
    if not f.exists(): continue
    txt = f.read_text(encoding="utf-8", errors="ignore")
    tables = re.findall(r"<table-wrap[^>]*>.*?</table-wrap>", txt, re.S)
    if len(tables) >= t_idx:
        t = tables[t_idx - 1]
        print(f"\n--- {pmcid} Table {t_idx} ---")
        rows = re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S)
        for r in rows[:18]:
            cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", r, re.S)]
            print(" ", cells)

print("\n=== 4. INSPECT ACS FIGSHARE SI PAGE ===", flush=True)
acs_html = curl_get("https://pubs.acs.org/doi/suppl/10.1021/acsomega.1c05296", 15)
print("ACS len:", len(acs_html))
for m in re.findall(r'https?://[^\s"\'<>]+(?:xlsx|xls|csv|zip|s001)[^\s"\'<>]*', acs_html, re.I)[:10]:
    print("  ACS:", m)
