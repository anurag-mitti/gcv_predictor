import subprocess
import json
import pdfplumber
import docx
from pathlib import Path

FIG_DIR = Path("A:/DEV/projectz/coal-v2/data/raw_harvest/figshare")

print("=== 1. FIGSHARE EXTRA INDIAN / JHARIA / COKING DATASETS ===", flush=True)
queries = [
    "Jharia coal proximate",
    "Dhanbad coal",
    "Indian coking coal",
    "Raniganj coal",
    "Talcher coal",
    "high ash Indian coal",
    "Gross calorific value coal ash",
]
seen = set()
articles = []
for q in queries:
    res = subprocess.run(
        ["curl.exe", "-sL", "--max-time", "12", "-X", "POST", "-H", "Content-Type: application/json",
         "-d", json.dumps({"search_for": q, "page_size": 15}), "https://api.figshare.com/v2/articles/search"],
        capture_output=True, text=True, errors="ignore"
    )
    try:
        for it in json.loads(res.stdout):
            aid = it.get("id")
            if aid and aid not in seen:
                seen.add(aid)
                title = (it.get("title") or "").replace("\n", " ")
                articles.append((aid, title))
    except Exception as e:
        print("err", q, e)

print(f"Found {len(articles)} unique Figshare articles. Checking attached files...")
for aid, title in articles:
    if any(k in title.lower() for k in ["coal", "gcv", "calorific", "jharia", "raniganj", "talcher", "coking", "proximate"]):
        res = subprocess.run(["curl.exe", "-sL", "--max-time", "10", f"https://api.figshare.com/v2/articles/{aid}"], capture_output=True, text=True, errors="ignore")
        try:
            d = json.loads(res.stdout)
            files = [(f["name"], f["size"], f["download_url"]) for f in d.get("files", [])]
            if files:
                print(f"  [{aid}] {title[:75]} -> {files}")
        except:
            pass

print("\n=== 2. INSPECT indian_low_grade_si.pdf ===", flush=True)
with pdfplumber.open(str(FIG_DIR / "indian_low_grade_si.pdf")) as pdf:
    print("Pages:", len(pdf.pages))
    for i in range(min(4, len(pdf.pages))):
        txt = (pdf.pages[i].extract_text() or "").replace("\n", " ")
        print(f"  P{i+1}: {txt[:260]}")
