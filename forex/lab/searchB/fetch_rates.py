"""Download the FRED 3-month interbank rates searchB uses (IR3TIB01<CC>M156N, monthly, percent) into data/rates/.
Public data from FRED (OECD Main Economic Indicators); not redistributed in this repo. Run once before engine.py:

    python fetch_rates.py
"""
import os, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
CODES = ["US", "EZ", "JP", "GB", "CH", "AU", "CA", "NZ", "NO", "SE"]


def url(code):
    return f"https://fred.stlouisfed.org/graph/fredgraph.csv?id=IR3TIB01{code}M156N"


if __name__ == "__main__":
    out = os.path.join(HERE, "data", "rates")
    os.makedirs(out, exist_ok=True)
    for c in CODES:
        p = os.path.join(out, f"IR3TIB01{c}M156N.csv")
        raw = urllib.request.urlopen(url(c), timeout=60).read()
        tmp = p + ".tmp"
        with open(tmp, "wb") as fh:
            fh.write(raw)
        os.replace(tmp, p)
        print(c, len(raw), "bytes")
