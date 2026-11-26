from pathlib import Path
import study,arc,numpy as np,pandas as pd,time,csv,sys
from scipy.optimize import LinearConstraint
R=Path(__file__).resolve().parent; (R/'schedules').mkdir(exist_ok=True)
prior=pd.read_csv(R/'stages.csv') if (R/'stages.csv').exists() else pd.DataFrame()
done=set(zip(prior.case,prior.model,prior.solver)) if len(prior) else set()
for duration in (338,300,260):
 study.P=arc.P=duration
 for seed in range(1,6):
  case=f'thermal_{duration}_{seed}';path=R/f'large_224_{seed}_het.txt';records=[]
  for model in ('M6','M7'):
   m=study.build(path,model)
   for solver in ('highs','cbc'):
    if (case,model,solver) in done:continue
    start=time.perf_counter();r,s=study.solve(m,solver,m['ow'],limit=15)
    study.append('stages.csv',dict(case=case,model=model,solver=solver,stage=1,**s))
    if not s['certified']:continue
    W=round(-r.fun);rr,ss=study.solve(m,solver,m['oc'],[LinearConstraint(m['ow'],-W,-W)],limit=15)
    study.append('stages.csv',dict(case=case,model=model,solver=solver,stage=2,**ss))
    if not ss['certified']:continue
    try:rec,rows=study.reconstruct(m,rr)
    except Exception as ex:
     study.append('anomalies.csv',dict(case=case,model=model,solver=solver,claimed_W=W,reconstructed_W=None,error=repr(ex)));continue
    if rec['W']!=W:
     study.append('anomalies.csv',dict(case=case,model=model,solver=solver,claimed_W=W,reconstructed_W=rec['W'],error='reconstruction exceeds claimed global optimum'));pd.DataFrame(rows).to_csv(R/'schedules'/f'{case}_{model}_{solver}_anomaly.csv',index=False);continue
    name=f'{case}_{model}_{solver}.csv';pd.DataFrame(rows).to_csv(R/'schedules'/name,index=False)
    study.append('results.csv',dict(case=case,P=duration,seed=seed,model=model,solver=solver,N=m['N'],M=m['M'],integer=m['integer'],variables=m['vars'],constraints=m['rows'],nnz=m['nnz'],build_sec=m['build_sec'],solve_sec=s['sec']+ss['sec'],**rec));print(case,model,solver,W,rec['C'],flush=True)
