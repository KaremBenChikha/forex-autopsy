import hyp
N = "pre-registered design run"
ins = "AUD_USD"
hyp.run("h4", ins, "design", note=N + " (AUD home hours: short)", side=-1, s="10:00", e="16:00", z="S")
hyp.run("h4", ins, "design", note=N + " (outside home hours: long; map hour 6 London t=4.0)", side=+1, s="04:00", e="07:30", z="L")
hyp.run("h3", ins, "design", note=N, s0="00:00", s1="10:00", z="L", ex="15:30")
