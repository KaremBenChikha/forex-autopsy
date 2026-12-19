import hyp
for ins in ["EUR_USD", "GBP_USD"]:
    hyp.run("h3", ins, "design", note="H3 last-hour (fixed)", s0="p17:00", s1="15:00", z="N", ex="16:45")
