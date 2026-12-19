import hyp, lib
hyp.PER["design_sub"] = ("2010-01-01", "2011-12-01")
for h, kw in [("h4", dict(side=-1, s="08:00", e="12:00")), ("h3", {}), ("h2", {}), ("h2", dict(fade=1)), ("h1", dict(k=0.0))]:
    hyp.run(h, "EUR_USD", "design_sub", log=True, note="debug run of the simulator (counts as a trial)", **kw)
