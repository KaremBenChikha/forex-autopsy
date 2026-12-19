import hyp
# the ONE holdout run: nearest miss (failed design rules; run only to complete the table)
hyp.run("h2", "GBP_USD", "hold", note="HOLDOUT, single run, nearest miss", volk=60, fade=1, ex="12:00")
