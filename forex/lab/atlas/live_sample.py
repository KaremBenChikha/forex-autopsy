"""Poll OANDA pricing (read-only) for the atlas pairs; append bid/ask to atlas/live_samples.csv. usage: live_sample.py SECONDS INTERVAL"""
import sys, time, os
FOREX = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../.."))  # the forex/ folder
sys.path.insert(0, (FOREX + "/lab/common"))
import oanda_data as o
PAIRS = "EUR_USD,USD_JPY,GBP_USD,AUD_USD,USD_CAD,USD_CHF,NZD_USD,EUR_JPY,GBP_JPY,EUR_GBP"
out = os.path.dirname(os.path.abspath(__file__)) + "/live_samples.csv"
acct = o._env()["OANDA_ACCOUNT_ID"]
new = not os.path.exists(out)
f = open(out, "a")
if new: f.write("utc,instrument,bid,ask,tradeable\n")
end = time.time() + float(sys.argv[1])
while time.time() < end:
    js = o.get(f"/v3/accounts/{acct}/pricing", instruments=PAIRS)
    for p in js["prices"]:
        f.write(f'{p["time"]},{p["instrument"]},{p["bids"][0]["price"]},{p["asks"][0]["price"]},{p["tradeable"]}\n')
    f.flush(); time.sleep(float(sys.argv[2]))
