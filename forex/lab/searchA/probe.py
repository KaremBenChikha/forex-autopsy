import sys, os
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import oanda_data as o
for ins in ["USD_JPY","EUR_USD"]:
  for g in ["M1","S5"]:
    for frm in ["2002-01-01T00:00:00Z","2005-01-03T00:00:00Z","2008-01-03T00:00:00Z","2010-01-04T00:00:00Z"]:
        js = o.get(f"/v3/instruments/{ins}/candles", price="BA", granularity=g, count=3, **{"from": frm})
        cs = js.get("candles", [])
        print(ins, g, frm, [c["time"] for c in cs][:1], cs[0]["bid"] if cs else None, cs[0]["ask"] if cs else None)
