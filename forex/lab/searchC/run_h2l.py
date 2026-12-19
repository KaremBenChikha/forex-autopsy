import hyp
N = "H2 fade with limit orders at the Asian-range edge (h1 engine)"
for ins in ["EUR_USD", "GBP_USD"]:
    for tgt in (1, 0):
        hyp.run("h1", ins, "design", note=N, k=0.0, rs="00:00", re="07:00", te="10:00", ex="12:00", minw=10.0, tgt=tgt)
