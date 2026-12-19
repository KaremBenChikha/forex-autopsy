"""Markdown tables from results/report_rows.csv and results/benchmarks.csv -> results/table.md, results/bench.md"""
import os, pandas as pd
from lab import ROOT
R = pd.read_csv(os.path.join(ROOT, 'results', 'report_rows.csv'))
B = pd.read_csv(os.path.join(ROOT, 'results', 'benchmarks.csv'))
P = ['design', 'valid', 'holdout']
def cell(r): return f"{r.cagr*100:.1f} / {r.vol*100:.1f} / {r.sharpe:.2f} / {r.mdd*100:.0f}"
def pf(r): return ('P' if r.pass_ibkr else 'F') if r is not None else '-'
out = ['| ID | Family | Design CAGR/vol/Sh/DD | Valid CAGR/vol/Sh/DD | Holdout CAGR/vol/Sh/DD | In mkt % | Orders/yr | Cost drag %/yr IB / WS-USD / WS-CAD | SPY same window (last period run) CAGR/Sh/DD | Pass D/V/H |',
       '|---|---|---|---|---|---|---|---|---|---|']
for vid, g in R.groupby('id', sort=False):
    d = {r.period: r for r in g.itertuples()}
    last = d[[p for p in P if p in d][-1]]
    out.append(f"| {vid} | {last.family} | " + ' | '.join(cell(d[p]) if p in d else '-' for p in P) +
               f" | {last.inmkt*100:.0f} | {last.orders_yr:.0f} | {last.drag_ibkr*100:.1f} / {last.drag_wsusd*100:.1f} / {last.drag_wscad*100:.1f} |"
               f" {last.spy_cagr*100:.1f} / {last.spy_sharpe:.2f} / {last.spy_mdd*100:.0f} | " + '/'.join(pf(d.get(p)) for p in P) + ' |')
open(os.path.join(ROOT, 'results', 'table.md'), 'w').write('\n'.join(out) + '\n')
b = ['| Benchmark | Regime | Design CAGR/vol/Sh/DD | Valid CAGR/vol/Sh/DD | Holdout CAGR/vol/Sh/DD |', '|---|---|---|---|---|']
for (k, reg), g in B.groupby(['bench', 'regime'], sort=False):
    d = {r.period: r for r in g.itertuples()}
    b.append(f"| {k} | {reg} | " + ' | '.join(cell(d[p]) if p in d else '-' for p in P) + ' |')
open(os.path.join(ROOT, 'results', 'bench.md'), 'w').write('\n'.join(b) + '\n')
print('\n'.join(b)); print(len(out) - 2, 'rows')
