from pathlib import Path
import time,sys,subprocess
import pandas as pd
from scipy.optimize import milp
import compare,arc,path_model
R=Path(__file__).resolve().parent;out=R/'equal_time';out.mkdir(exist_ok=True);(R/'schedules').mkdir(exist_ok=True)
refs=pd.read_csv(R/'cases.csv').query("suite=='benchmark'").set_index('case'); budget=float(sys.argv[1]); seeds=int(sys.argv[2]); cases=sys.argv[3:] or ['I5','I6','I7']; reserve=min(.15,budget*.15)
for case in cases:
 ref=refs.loc[case]; inp=out/(case+'.txt');inp.write_bytes((R/'inputs'/inp.name).read_bytes());M=int(inp.read_text().split()[0]);rows=[]
 for m in ['M2','M6']:
  st=time.perf_counter();calls=[]
  def instrument(c,**kw):
   kw['options'].update(time_limit=max(.001,budget-reserve-(time.perf_counter()-st)),mip_rel_gap=0,mip_abs_gap=0,presolve=True,threads=1,random_seed=0);r=milp(c,**kw);calls.append(r.status);return r
  arc.milp=path_model.milp=instrument
  a={};err=''
  try:a=arc.solve(inp,M,limit=budget) if m=='M6' else path_model.solve_case(inp,False,False)
  except Exception as ex:err=repr(ex)
  elapsed=time.perf_counter()-st;w=a.get('moves');c=a.get('cost');rows.append(dict(case=case,method=m,seed=0,wall_sec=elapsed,budget=budget,within_budget=elapsed<=budget,moves=w,cost=c,verified=a.get('verified',False),lex_hit=bool(a.get('verified',False) and w==ref.ref_moves and abs(c-ref.ref_cost)<1e-5),proven=bool(len(calls)==2 and all(s==0 for s in calls)),error=err));print(case,m,elapsed,w,c,flush=True)
 for seed in range(1,seeds+1):
  st=time.perf_counter();p=subprocess.check_output([str(R/'heuristics_timed'),'1',str(seed),str(budget-reserve)],input=inp.read_text(),text=True);line=p.splitlines()[-1];method,rep,v,w,c,sec,pat=line.split(',');v,w,c=int(v),int(w),int(c);verified=False
  if v==0:
   ww,cc,vv=compare.verify(inp,pat);assert (ww,cc,vv)==(w,c,0);verified=True
  elapsed=time.perf_counter()-st;rows.append(dict(case=case,method=method,seed=seed,wall_sec=elapsed,budget=budget,within_budget=elapsed<=budget,moves=w if verified else None,cost=c/6000000 if verified else None,verified=verified,lex_hit=bool(verified and w==ref.ref_moves and abs(c/6000000-ref.ref_cost)<1e-5),proven=False,pattern=pat,search_sec=float(sec)));print(case,method,seed,elapsed,w,c/6000000,flush=True)
  pd.DataFrame(rows).to_csv(out/f'{case}_{budget:g}_summary.csv',index=False)
