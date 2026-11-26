from pathlib import Path
import sys,time,json,platform
import pandas as pd,scipy
from scipy.optimize import milp
from scipy.optimize._highspy._core import _Highs
import arc,path_model,cbc_backend
R=Path(__file__).resolve().parent
solver=sys.argv[1]; tier=sys.argv[2]; budget=int(sys.argv[3]); backend=milp if solver=='highs' else cbc_backend.milp
ref=pd.read_csv(R/'cases.csv').query("suite == 'benchmark'").set_index('case'); raw=pd.read_csv(R/'reference.csv'); rows=[]; stages=[]
if tier=='frontier':tasks=[(f'buffer_{b}',5,m,solver=='cbc',1) for b in [0,108,109,157,158,217,218,261,262,446,447] for m in ['M3','M6']]
elif tier=='core': tasks=[(f'I{i}',int(ref.loc[f'I{i}','initial_high']),m,True,1) for m in ['M6','M5','M2','M3','M4'] for i in range(1,8)]
elif tier=='M6':tasks=[(f'I{i}',int(ref.loc[f'I{i}','initial_high']),'M6',True,1) for i in range(1,8)]
elif tier=='anomaly':tasks=[('homogeneous_120_s301',5,'M6',p,s) for p in [True,False] for s in [1,24000]]
elif tier=='M3_anomaly':tasks=[(f'large_56_{i}_hom',10,'M3',p,s) for i in range(1,6) for p in [True,False] for s in [1]]
elif tier=='M3_target':tasks=[('large_56_2_hom',10,'M3',p,s) for p in [True,False] for s in [1,24000]]
else:raise ValueError(tier)
if len(sys.argv)>4 and sys.argv[4]=='resume':
 rows=pd.read_csv(R/f'{solver}_{tier}_summary.csv').to_dict('records'); stages=pd.read_csv(R/f'{solver}_{tier}_stages.csv').to_dict('records'); tasks=tasks[len(rows):]
for case,MH,method,presolve,scale in tasks:
 calls=[]
 def instrument(c,**kw):
  kw['options'].update(time_limit=budget,presolve=presolve,mip_rel_gap=0,mip_abs_gap=0,threads=1,random_seed=0)
  s=scale if len(calls)==1 else 1; st=time.perf_counter();res=backend(c*s,**kw); sec=time.perf_counter()-st
  if res.fun is not None:res.fun/=s
  if getattr(res,'mip_dual_bound',None) is not None:res.mip_dual_bound/=s
  calls.append(dict(case=case,initial_high=MH,method=method,solver=solver,presolve=presolve,cost_scale=scale,stage=len(calls)+1,status=int(res.status),message=res.message,primal=res.fun,dual=getattr(res,'mip_dual_bound',None),gap=getattr(res,'mip_gap',None),nodes=getattr(res,'mip_node_count',None),sec=sec))
  return res
 arc.milp=path_model.milp=instrument; st=time.perf_counter();err='';a={}
 try:
  inp=R/'inputs'/f'{case}.txt';a=arc.solve(inp,MH,limit=budget,presolve=presolve) if method=='M6' else path_model.solve_case(inp,method in ['M3','M5'],method in ['M4','M5'])
 except Exception as e:err=repr(e)
 expected=raw[(raw.case==case)&(raw.initial_high==MH)];w,c=expected.iloc[0][['moves','cost']]
 agreement=bool(a.get('verified',False) and a.get('moves')==w and abs(a.get('cost',0)-c)<1e-5) if pd.notna(w) else len(calls)==1 and calls[0]['status']==2
 bounds=len(calls)==2 and all(x['status']==0 and x['primal'] is not None and x['dual'] is not None and abs(x['primal']-x['dual'])<1e-5 for x in calls)
 rec=dict(case=case,method=method,solver=solver,initial_high=MH,presolve=presolve,cost_scale=scale,reference_moves=w,reference_cost=c,moves=a.get('moves'),cost=a.get('cost'),verified=bool(a.get('verified',False)),matches_reference=agreement,bounds_agree=bounds,wall_sec=time.perf_counter()-st,integer_vars=a.get('integer_vars'),error=err)
 rows.append(rec);stages.extend(calls);pd.DataFrame(rows).to_csv(R/f'{solver}_{tier}_summary.csv',index=False);pd.DataFrame(stages).to_csv(R/f'{solver}_{tier}_stages.csv',index=False)
 print(case,method,presolve,scale,agreement,bounds,round(rec['wall_sec'],3),err,flush=True)
 if a.get('verified',False):
  f=(R/'schedules'/f'{case}_H{MH}_M6.csv') if method=='M6' else (R/f'{case}_{int(method in ["M3","M5"])}_{int(method in ["M4","M5"])}_assignment.csv')
  if f.exists():f.replace(R/'schedules'/f'{solver}_{tier}_{case}_{method}_{int(presolve)}_{scale}.csv')
(R/f'{solver}_{tier}_environment.json').write_text(json.dumps(dict(python=sys.version,platform=platform.platform(),scipy=scipy.__version__,highs=_Highs().version(),cbc=cbc_backend.version().decode(),threads=1,highs_seed=0,cbc_seeds=1,limit=budget,absolute_gap=0,relative_gap=0),indent=2))
