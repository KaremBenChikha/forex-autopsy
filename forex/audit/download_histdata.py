"""Download HistData.com free 1-minute ASCII bars (bid) for EURUSD and USDJPY, 2012 to Nov 2026.
One zip per pair per year (per month for the current year). Sequential, polite pauses. Skips cached files."""
import os, re, sys, time, urllib.request, urllib.parse

FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))  # the forex/ folder
OUT = (FOREX + "/raw/histdata")
BASE = "https://www.histdata.com"
UA = {"User-Agent": "Mozilla/5.0"}

def fetch(pair, year, month=None):
    name = f"{pair}_{year}" + (f"{month:02d}" if month else "") + ".zip"
    out = os.path.join(OUT, name)
    if os.path.exists(out):
        return "cached " + name
    page = f"{BASE}/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/{pair.lower()}/{year}" + (f"/{month}" if month else "")
    html = urllib.request.urlopen(urllib.request.Request(page, headers=UA), timeout=60).read().decode("utf-8", "replace")
    form = re.search(r'<form id="file_down".*?</form>', html, re.S).group(0)
    fields = dict(re.findall(r'name="(\w+)" id="\w+" value="([^"]*)"', form))
    req = urllib.request.Request(BASE + "/get.php", data=urllib.parse.urlencode(fields).encode(),
                                 headers={**UA, "Referer": page, "Content-Type": "application/x-www-form-urlencoded"})
    data = urllib.request.urlopen(req, timeout=300).read()
    if data[:2] != b"PK":
        return f"FAIL {name}: not a zip ({len(data)} bytes)"
    open(out + ".part", "wb").write(data)
    os.replace(out + ".part", out)
    return f"ok {name} {len(data)//1024} KB"

jobs = [(p, y, None) for p in ("EURUSD", "USDJPY") for y in range(2012, 2026)]
jobs += [(p, 2026, m) for p in ("EURUSD", "USDJPY") for m in range(1, 12)]
for j in jobs:
    try:
        print(fetch(*j), flush=True)
    except Exception as e:
        print("FAIL", j, e, flush=True)
    time.sleep(3)
print("done", flush=True)
