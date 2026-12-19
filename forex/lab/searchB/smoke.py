import time
from engine import *
from strategies import *
t=time.time(); d=load_all(); print('load', time.time()-t, d['T'], d['dates'][0], d['dates'][-1])
print('markup', dict(zip(PAIRS, np.round(d['markup']*100,2))))
sig=sigma_exec()
W=to_exec(trend_ma(MAJ9))
t=time.time(); res,m=run('smoke',{},W,'DESIGN',log=False,sigma=sig,stop_k=5,trail=True); print(time.time()-t)
print(fmt(m))
