import hyp
N = "pre-registered design run"
ins = "USD_JPY"
hyp.run("h3", ins, "design", note=N, s0="00:00", s1="10:00", z="L", ex="15:30")
hyp.run("h3", ins, "design", note=N, s0="03:00", s1="10:30", z="N", ex="16:30")
hyp.run("h4", ins, "design", note=N + " (JPY home hours; overlaps the Tokyo fix)", side=+1, s="09:00", e="15:00", z="T")
hyp.run("h4", ins, "design", note=N + " (USD home hours afternoon)", side=-1, s="12:00", e="16:30", z="N")
