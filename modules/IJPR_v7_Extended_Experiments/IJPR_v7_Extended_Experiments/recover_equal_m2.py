from pathlib import Path
import time,json,sys
import pandas as pd
from scipy.optimize import milp
import path_model_recover as model
R=Path(__file__).resolve().parent;out=R/'equal_time'/'incumbent_recovery';out.mkdir(exist_ok=True);model.R=out
budget=float(sys.argv[1]) if len(sys.argv)>1 else 2; case='I7';inp=R/'inputs'/f'{case}.txt';st=time.perf_counter();calls=[]
def instrument(c,**kw):
 kw['options'].update(time_limit=max(.001,budget-.15-(time.perf_counter()-st)),mip_rel_gap=0,mip_abs_gap=0,presolve=True,threads=1,random_seed=0);t=time.perf_counter();r=milp(c,**kw);calls.append(dict(stage=len(calls)+1,status=int(r.status),primal=r.fun,dual=getattr(r,'mip_dual_bound',None),gap=getattr(r,'mip_gap',None),sec=time.perf_counter()-t));return r
model.milp=instrument
try:a=model.solve_case(inp,False,False)
except Exception as ex:a={'error':repr(ex)}
a.update(wall_sec=time.perf_counter()-st,budget=budget,case=case,method='M2');a['within_budget']=a['wall_sec']<=budget;a['proven']=len(calls)==2 and all(x['status']==0 for x in calls);a['lex_hit']=bool(a.get('verified') and a.get('moves')==12450 and abs(a.get('cost',0)-36786.14020833333)<1e-5);pd.DataFrame([a]).to_csv(out/'summary.csv',index=False);pd.DataFrame(calls).to_csv(out/'stages.csv',index=False);print(a);print(calls)
