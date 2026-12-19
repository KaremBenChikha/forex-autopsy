import sys, json
sys.path.insert(0, "../common")
import oanda_data as od
env = od._env()
js = od.get(f"/v3/accounts/{env['OANDA_ACCOUNT_ID']}/instruments")
out = []
for i in js["instruments"]:
    out.append({k: i.get(k) for k in ("name", "type", "displayName", "pipLocation", "marginRate", "minimumTradeSize", "financing")})
json.dump(out, open("instruments.json", "w"), indent=1)
print(len(out))
from collections import Counter
print(Counter(o["type"] for o in out))
print(sorted(o["name"] for o in out if o["type"] != "CURRENCY"))
