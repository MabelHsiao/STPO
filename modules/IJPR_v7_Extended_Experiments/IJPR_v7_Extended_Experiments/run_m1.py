from pathlib import Path
import sys,time,json,platform
import pandas as pd,scipy
from scipy.optimize import milp
import position_model
R=Path(__file__).resolve().parent
budget=float(sys.argv[1]); solver=sys.argv[2]; cases=sys.argv[3:] or [f'I{i}' for i in range(1,8)]
if solver=='cbc':
 import cbc_backend
 backend=cbc_backend.milp
else: backend=milp
out=R/f'{solver}_{budget:g}';out.mkdir(exist_ok=True); (out/'inputs').mkdir(exist_ok=True)
refs=pd.read_csv(R/'cases.csv').query("suite == 'benchmark'").set_index('case')
for case in cases:
 inp=out/'inputs'/f'{case}.txt';inp.write_bytes((R/'inputs'/inp.name).read_bytes()); calls=[]
 def instrument(c,**kw):
  kw['options'].update(time_limit=budget,presolve=True,mip_rel_gap=0,mip_abs_gap=0,threads=1,random_seed=0)
  t=time.perf_counter();res=backend(c,**kw);calls.append(dict(case=case,stage=len(calls)+1,status=int(res.status),message=res.message,primal=res.fun,dual=getattr(res,'mip_dual_bound',None),gap=getattr(res,'mip_gap',None),nodes=getattr(res,'mip_node_count',None),solve_sec=time.perf_counter()-t));pd.DataFrame(calls).to_csv(out/f'{case}_stages.csv',index=False);print('STAGE',case,len(calls),res.status,res.fun,getattr(res,'mip_dual_bound',None),flush=True);return res
 position_model.milp=instrument; t=time.perf_counter();a={};error=''
 try:a=position_model.solve_case(inp)
 except Exception as ex:error=repr(ex)
 ref=refs.loc[case]; cert=len(calls)==2 and all(x['status']==0 and x['primal'] is not None and x['dual'] is not None and abs(x['primal']-x['dual'])<1e-5 for x in calls)
 a.update(case=case,solver=solver,budget=budget,wall_sec=time.perf_counter()-t,error=error,ref_moves=ref.ref_moves,ref_cost=ref.ref_cost,bounds_agree=cert,matches_reference=bool(a.get('verified',False) and a.get('moves')==ref.ref_moves and abs(a.get('cost',0)-ref.ref_cost)<1e-5));pd.DataFrame([a]).to_csv(out/f'{case}_summary.csv',index=False);pd.DataFrame(calls).to_csv(out/f'{case}_stages.csv',index=False); print(case,a.get('status_moves'),a.get('status_cost'),a.get('moves_inc'),a.get('moves_bound'),a.get('cost'),a['wall_sec'],error,flush=True)
(out/'environment.json').write_text(json.dumps(dict(python=sys.version,platform=platform.platform(),scipy=scipy.__version__,threads=1,seed=0,budget=budget,solver=solver),indent=2))
