import hyp
N = "H5 volatility filter: ADR20 >= volk x (spread at signal + slippage)"
for volk in (60, 80):
    hyp.run("h4", "EUR_USD", "design", note=N, volk=volk, side=-1, s="08:00", e="13:00", z="L")
    hyp.run("h2", "EUR_USD", "design", note=N, volk=volk, fade=1, ex="12:00")
    hyp.run("h2", "GBP_USD", "design", note=N, volk=volk, fade=1, ex="12:00")
