import hyp, lib
hyp.PER["dbg"] = ("2010-01-01", "2011-12-01")
for h, kw in [("h4", dict(side=-1, s="08:00", e="12:00")), ("h3", {}), ("h2", {}), ("h2", dict(fade=1)), ("h1", dict(k=0.0))]:
    m1, m5, res = hyp.run(h, "EUR_USD", "dbg", log=False, **kw)
    r = res[1]; print(r[r.filled].head(3).to_string()); print(r.exit_kind.value_counts().to_dict())
