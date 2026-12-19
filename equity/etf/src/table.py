import pandas as pd, numpy as np
t = pd.read_csv('trials.csv').drop_duplicates(['vid', 'period', 'regime'], keep='last')
t = t[~t.vid.str.contains('__rb_')]
order = {'design': 0, 'valid': 1, 'holdout': 2}
pc = lambda x: f'{100*x:.1f}'
lines = ['| Variant | Fam | Period (dates) | CAGR % | Vol % | Sharpe | MaxDD % | Turnover/yr | Trades/yr | Cost drag %/yr IBKR / WS-CAD / WS-USD | Pass IBKR / WS-CAD / WS-USD | SPY CAGR / Sharpe / DD | 60/40 CAGR / Sharpe / DD | T-bill CAGR |',
         '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
for (vid, per), g in sorted(t.groupby(['vid', 'period']), key=lambda kv: (kv[1].family.iloc[0], kv[0][0], order[kv[0][1]])):
    g = g.set_index('regime'); i = g.loc['IBKR']
    cd = ' / '.join(pc(g.loc[r, 'cost_drag']) if r in g.index else '-' for r in ('IBKR', 'WS_CAD', 'WS_USD'))
    ps = ' / '.join(g.loc[r, 'pass'] if r in g.index else '-' for r in ('IBKR', 'WS_CAD', 'WS_USD'))
    lines.append(f"| {vid} | {i.family.split()[0]} | {per} ({i.start[:7]}..{i.end[:7]}) | {pc(i.cagr)} | {pc(i.vol)} | {i.sharpe:.2f} | {pc(i.maxdd)} | "
                 f"{i.turnover:.2f} | {i.trades_yr:.1f} | {cd} | {ps} | {pc(i.SPY_cagr)} / {i.SPY_sharpe:.2f} / {pc(i.SPY_maxdd)} | "
                 f"{pc(i['6040_cagr'])} / {i['6040_sharpe']:.2f} / {pc(i['6040_maxdd'])}{'*' if i.bond60=='VBMFX' else ''} | {pc(i.TBILL_cagr)} |")
open('table.md', 'w').write('\n'.join(lines) + '\n'); print(len(lines) - 2, 'rows')
