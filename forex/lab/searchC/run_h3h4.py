import hyp
N = "pre-registered design run"
for ins in ["EUR_USD", "GBP_USD"]:
    # H3 momentum: London first hours -> rest of London; NY morning -> NY afternoon; day-so-far -> last hour
    if ins != "EUR_USD":  # EUR_USD London run already logged before the 17:00 fix
        hyp.run("h3", ins, "design", note=N, s0="00:00", s1="10:00", z="L", ex="15:30")
    hyp.run("h3", ins, "design", note=N, s0="03:00", s1="10:30", z="N", ex="16:30")
    hyp.run("h3", ins, "design", note=N, s0="17:00", s1="15:00", z="N", ex="16:45")  # s0 17:00 same date NY: see note
    # H7 (own): London morning move reverses in the NY overlap
    hyp.run("h3", ins, "design", note=N, s0="07:00", s1="12:00", z="L", ex="15:30", rev=1)
    # H4 home-hours depreciation: short the European currency in European hours; long it in US afternoon
    hyp.run("h4", ins, "design", note=N, side=-1, s="08:00", e="13:00", z="L")
    hyp.run("h4", ins, "design", note=N, side=+1, s="12:00", e="16:30", z="N")
