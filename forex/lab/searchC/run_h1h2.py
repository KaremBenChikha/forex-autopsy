import hyp
N = "pre-registered design run"
for ins in ["EUR_GBP", "AUD_NZD", "EUR_USD"]:
    for k in (0.0, 0.25):
        hyp.run("h1", ins, "design", note=N, k=k)
for ins in ["EUR_USD", "GBP_USD"]:
    for fade in (0, 1):
        for ex in ("12:00", "15:30"):
            hyp.run("h2", ins, "design", note=N, fade=fade, ex=ex)
