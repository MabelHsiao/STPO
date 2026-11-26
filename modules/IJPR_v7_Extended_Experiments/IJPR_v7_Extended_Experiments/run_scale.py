from pathlib import Path
import sys,time
import numpy as np,pandas as pd
from scipy.optimize import milp
import path_model,arc
R=Path(__file__).resolve().parent; out=R/'scale';out.mkdir(exist_ok=True);(R/'schedules').mkdir(exist_ok=True)
B=np.loadtxt(R/'inputs/I1.txt',skiprows=1,dtype=int); budget=float(sys.argv[1]); seed=int(sys.argv[2]); sizes=[int(x) for x in sys.argv[3:]] or [448,896,1792]
for N in sizes:
 M=N*5//28; nh=N//2; nl=N-nh;rng=np.random.default_rng(20261124+seed+N); ds=np.concatenate([np.sort(rng.choice(B[:14,0],nh)+rng.integers(-25,26,nh)),np.sort(rng.choice(B[14:,0],nl)+rng.integers(-25,26,nl))]);w=rng.integers(50,150,N);w[rng.choice(N,N//5,replace=False)]=150
 for tag,qty in [('hom',np.full(N,150)),('het',w)]:
  case=f'large_{N}_{seed}_{tag}';p=out/(case+'.txt');np.savetxt(p,np.c_[ds,qty],fmt='%d',header=f'{M} {nh} {nl}',comments=''); records=[];stages=[]
  for model in ['M2','M6']:
   calls=[]
   def instrument(c,**kw):
    kw['options'].update(time_limit=budget,mip_rel_gap=0,mip_abs_gap=0,presolve=True,threads=1,random_seed=0);st=time.perf_counter();r=milp(c,**kw);calls.append(dict(case=case,model=model,stage=len(calls)+1,status=int(r.status),primal=r.fun,dual=getattr(r,'mip_dual_bound',None),gap=getattr(r,'mip_gap',None),nodes=getattr(r,'mip_node_count',None),solve_sec=time.perf_counter()-st));return r
   path_model.milp=arc.milp=instrument;st=time.perf_counter();a={};err=''
   try:a=arc.solve(p,M,limit=budget) if model=='M6' else path_model.solve_case(p,False,False)
   except Exception as ex:err=repr(ex)
   a.update(case=case,model=model,seed=seed,N=N,M=M,structure=tag,error=err,wall_sec=time.perf_counter()-st,bounds_agree=len(calls)==2 and all(x['status']==0 and x['primal'] is not None and x['dual'] is not None and abs(x['primal']-x['dual'])<1e-5 for x in calls));records.append(a);stages.extend(calls);pd.DataFrame(records).to_csv(out/(case+'_summary.csv'),index=False);pd.DataFrame(stages).to_csv(out/(case+'_stages.csv'),index=False);print(case,model,a.get('moves'),a.get('cost'),a.get('integer_vars'),a['wall_sec'],err,flush=True)
