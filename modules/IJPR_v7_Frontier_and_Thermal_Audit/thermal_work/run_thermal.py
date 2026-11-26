from pathlib import Path
import sys,time
import pandas as pd
from scipy.optimize import milp
import path_model,arc
R=Path(__file__).resolve().parent;out=R/'thermal';out.mkdir(exist_ok=True);(R/'schedules').mkdir(exist_ok=True)
budget=float(sys.argv[1]); seed=int(sys.argv[2]); original=Path(sys.argv[3]); durations=[int(x) for x in sys.argv[4:]] or [338,300,260]
M=int(original.read_text().split()[0])
for P in durations:
 path_model.P=arc.P=P;case=f'thermal_{P}_{seed}';inp=out/(case+'.txt');inp.write_bytes(original.read_bytes());records=[];stages=[]
 for model in ['M2','M5','M6']:
  calls=[]
  def instrument(c,**kw):
   kw['options'].update(time_limit=budget,mip_rel_gap=0,mip_abs_gap=0,presolve=True,threads=1,random_seed=0);st=time.perf_counter();r=milp(c,**kw);calls.append(dict(case=case,model=model,stage=len(calls)+1,status=int(r.status),primal=r.fun,dual=getattr(r,'mip_dual_bound',None),gap=getattr(r,'mip_gap',None),nodes=getattr(r,'mip_node_count',None),solve_sec=time.perf_counter()-st));return r
  path_model.milp=arc.milp=instrument;st=time.perf_counter();a={};err=''
  try:a=arc.solve(inp,M,limit=budget) if model=='M6' else path_model.solve_case(inp,model=='M5',model=='M5')
  except Exception as ex:err=repr(ex)
  a.update(case=case,model=model,seed=seed,process_min=P,error=err,wall_sec=time.perf_counter()-st,bounds_agree=len(calls)==2 and all(x['status']==0 and x['primal'] is not None and x['dual'] is not None and abs(x['primal']-x['dual'])<1e-5 for x in calls));records.append(a);stages.extend(calls);pd.DataFrame(records).to_csv(out/(case+'_summary.csv'),index=False);pd.DataFrame(stages).to_csv(out/(case+'_stages.csv'),index=False);print(case,model,a.get('paths'),a.get('nodes'),a.get('integer_vars'),a.get('moves'),a.get('cost'),a['wall_sec'],err,flush=True)
