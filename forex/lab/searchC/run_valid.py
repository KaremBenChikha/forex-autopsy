import hyp
N = "VALIDATION check of a nearest miss (failed design)"
hyp.run("h4", "EUR_USD", "valid", note=N, side=-1, s="08:00", e="13:00", z="L")
hyp.run("h2", "GBP_USD", "valid", note=N, volk=60, fade=1, ex="12:00")
