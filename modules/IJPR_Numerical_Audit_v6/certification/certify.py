from pathlib import Path
import sys, json, scipy, pandas as pd, numpy as np
from scipy.optimize import milp
from scipy.optimize._highspy._core import _Highs
import arc,path_model
R=Path(__file__).resolve().parent
ref=pd.read_csv(R/'reference.csv'); rec=[]; stages=[]
h=_Highs(); tol={k:h.getOptionValue(k)[1] for k in ['mip_feasibility_tolerance','primal_feasibility_tolerance','dual_feasibility_tolerance','mip_abs_gap']}
(R/'environment.json').write_text(json.dumps(dict(scipy=scipy.__version__,highs=h.version(),defaults=tol,presolve=False,threads=1,random_seed=0,mip_rel_gap=0,mip_abs_gap=0,time_limit_sec=30),indent=2))
for row in ref.itertuples():
 case,MH,method=row.case,int(row.initial_high),row.method
 if len(sys.argv)>1 and case.startswith('large') and sys.argv[1]=='core':continue
 calls=[]
 def instrument(c,**kwargs):
  kwargs['options'].update(presolve=False,time_limit=30,mip_rel_gap=0,mip_abs_gap=0,threads=1,random_seed=0)
  r=milp(c,**kwargs)
  calls.append(dict(case=case,initial_high=MH,method=method,stage=len(calls)+1,status=r.status,message=r.message,primal=r.fun,dual=getattr(r,'mip_dual_bound',None),gap=getattr(r,'mip_gap',None),nodes=getattr(r,'mip_node_count',None)))
  return r
 arc.milp=path_model.milp=instrument
 try:
  p=R/'inputs'/f'{case}.txt'; a=arc.solve(p,MH,limit=30,presolve=False) if method=='M6' else path_model.solve_case(p,method!='M2',method=='M5')
  good=a.get('verified',False) and a.get('moves')==row.moves and abs(a.get('cost',0)-row.cost)<1e-5
  agree=len(calls)==2 and all(x['status']==0 and abs(x['primal']-x['dual'])<1e-5 for x in calls)
  rec.append(dict(case=case,initial_high=MH,method=method,reference_moves=row.moves,reference_cost=row.cost,moves=a.get('moves'),cost=a.get('cost'),verified=good,bounds_agree=agree,error=''))
 except Exception as e:rec.append(dict(case=case,initial_high=MH,method=method,verified=False,bounds_agree=False,error=repr(e)))
 stages.extend(calls);pd.DataFrame(rec).to_csv(R/'certification.csv',index=False);pd.DataFrame(stages).to_csv(R/'solver_stages.csv',index=False)
 print(case,MH,method,rec[-1]['verified'],rec[-1]['bounds_agree'],flush=True)
