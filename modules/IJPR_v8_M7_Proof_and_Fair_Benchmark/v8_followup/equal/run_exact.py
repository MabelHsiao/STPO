from pathlib import Path
import sys,time,csv
import numpy as np
import pandas as pd
from scipy.optimize import milp,LinearConstraint
R=Path(__file__).resolve().parent;sys.path.insert(0,str(R.parent/'thermal'));import study,arc
import path_model
study.P=arc.P=338;refs={'I5':(4950,13289.2621666667),'I6':(6150,18495.1560416667),'I7':(12450,36786.1402083333)}
for case,(refw,refc) in refs.items():
 for model in ('M2','M6','M7'):
  start=time.perf_counter();calls=[];w=c=None;verified=proven=False;error=''
  try:
   if model=='M2':
    def instrument(obj,**kw):
     kw['options'].update(time_limit=max(.001,1.85-(time.perf_counter()-start)),mip_rel_gap=0,mip_abs_gap=0,threads=1,random_seed=0);cost=len(calls)==1;rr=milp(np.rint(obj*24000) if cost else obj,**kw);bd=getattr(rr,'mip_dual_bound',None);calls.append((rr.status,rr.fun,bd));
     if cost:
      if rr.fun is not None:rr.fun/=24000
      if bd is not None:rr.mip_dual_bound/=24000
     return rr
    path_model.milp=instrument;a=path_model.solve_case(R/f'{case}.txt',False,False);w=a.get('moves');c=a.get('cost');verified=bool(a.get('verified',False));proven=len(calls)==2 and all(s==0 and a is not None and b is not None and abs(a-b)<1e-4 for s,a,b in calls)
   else:
    m=study.build(R/f'{case}.txt',model);r,s=study.solve(m,'highs',m['ow'],limit=max(.001,1.85-(time.perf_counter()-start)));calls.append(s)
    if s['certified']:
     w=round(-r.fun);rr,ss=study.solve(m,'highs',m['oc'],[LinearConstraint(m['ow'],-w,-w)],limit=max(.001,1.85-(time.perf_counter()-start)));calls.append(ss)
     if ss['certified']:
      rec,rows=study.reconstruct(m,rr);assert rec['W']==w;c=rec['C'];verified=proven=True;pd.DataFrame(rows).to_csv(R/f'{case}_{model}_schedule.csv',index=False)
  except Exception as ex:error=repr(ex)
  wall=time.perf_counter()-start;hit=verified and wall<=2 and w==refw and abs(c-refc)<1e-5
  f=R/'exact.csv';exists=f.exists();rec=dict(case=case,model=model,budget=2,wall_sec=wall,within_budget=wall<=2,moves=w,cost=c,verified=verified,proven=proven,lex_hit=hit,error=error)
  with f.open('a',newline='') as h:
   wr=csv.DictWriter(h,fieldnames=list(rec));
   if not exists:wr.writeheader()
   wr.writerow(rec)
  print(rec,flush=True)
