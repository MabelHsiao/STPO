from pathlib import Path
import time
import pandas as pd
from scipy.optimize import milp
import cbc_backend,path_model
R=Path(__file__).resolve().parent
inp=R/'thermal/thermal_300_3.txt'; path_model.P=300
rows=[]; stages=[]
for solver,presolve in [('highs',False),('cbc',True)]:
 calls=[]; backend=milp if solver=='highs' else cbc_backend.milp
 def instrument(c,**kw):
  kw['options'].update(time_limit=15,presolve=presolve,mip_rel_gap=0,mip_abs_gap=0,threads=1,random_seed=0);st=time.perf_counter();r=backend(c,**kw);calls.append(dict(solver=solver,presolve=presolve,stage=len(calls)+1,status=r.status,primal=r.fun,dual=getattr(r,'mip_dual_bound',None),gap=getattr(r,'mip_gap',None),sec=time.perf_counter()-st));return r
 path_model.milp=instrument;a={};err=''
 try:a=path_model.solve_case(inp,True,True)
 except Exception as ex:err=repr(ex)
 a.update(solver=solver,presolve=presolve,error=err);rows.append(a);stages.extend(calls);pd.DataFrame(rows).to_csv('thermal_recheck.csv',index=False);pd.DataFrame(stages).to_csv('thermal_recheck_stages.csv',index=False)
 print(solver,presolve,a,flush=True)
 f=R/'thermal/thermal_300_3_1_1_assignment.csv'
 if a.get('verified') and f.exists():f.replace(R/f'thermal_300_3_M5_{solver}_recheck.csv')
