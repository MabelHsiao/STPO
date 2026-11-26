from pathlib import Path
import arc, numpy as np, pandas as pd
from scipy.optimize import milp
R=Path(__file__).resolve().parent
rows=[]
for presolve in (True,False):
 for scale in (1,24000):
  calls=[]
  def run(c,**kw):
   s=scale if len(calls)==1 else 1
   kw['options'].update(presolve=presolve,mip_abs_gap=0)
   r=milp(c*s,**kw)
   calls.append((r.status,None if r.fun is None else r.fun/s,None if getattr(r,'mip_dual_bound',None) is None else r.mip_dual_bound/s))
   if r.fun is not None:r.fun/=s
   if getattr(r,'mip_dual_bound',None) is not None:r.mip_dual_bound/=s
   return r
  arc.milp=run
  try:a=arc.solve(R/'inputs/homogeneous_120_s301.txt',5,presolve=presolve);error=''
  except Exception as e:a={};error=repr(e)
  rows.append(dict(presolve=presolve,cost_scale=scale,stage1=calls[0],stage2=calls[1] if len(calls)>1 else None,moves=a.get('moves'),cost=a.get('cost'),verified=a.get('verified',False),error=error))
pd.DataFrame(rows).to_csv(R/'anomaly_recheck.csv',index=False);print(pd.DataFrame(rows).to_string(index=False))
