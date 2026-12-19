import hyp
N = "pre-registered design run"
for k in (0.0, 0.25):
    hyp.run("h1", "EUR_CHF", "design", note=N, k=k)
# H10 (own): euro midday drift (map: EUR_USD 11:00-12:00 London -1.08bp, 0/11 years up) with a passive sell limit
hyp.run("h4", "EUR_USD", "design", note="H10 euro midday, market", side=-1, s="10:59", e="12:30", z="L")
hyp.run("h4", "EUR_USD", "design", note="H10 euro midday, passive limit at mid+0.5p", side=-1, s="10:45", e="12:30", z="L", lim=0.5, lexp=30)
