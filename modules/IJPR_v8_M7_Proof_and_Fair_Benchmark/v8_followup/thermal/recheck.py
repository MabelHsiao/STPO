from pathlib import Path
import study,arc,pandas as pd
from scipy.optimize import LinearConstraint
R=Path(__file__).resolve().parent;study.P=arc.P=300;m=study.build(R/'large_224_2_het.txt','M7')
for presolve in (True,False):
 r,s=study.solve(m,'highs',m['ow'],limit=30,presolve=presolve);study.append('recheck.csv',dict(presolve=presolve,stage=1,**s,reconstructed_W=None));W=round(-r.fun) if s['certified'] else None
 if W is None:continue
 rr,ss=study.solve(m,'highs',m['oc'],[LinearConstraint(m['ow'],-W,-W)],limit=30,presolve=presolve)
 rec=None
 if ss['certified']:
  rec,rows=study.reconstruct(m,rr);pd.DataFrame(rows).to_csv(R/'schedules'/f'recheck_{int(presolve)}.csv',index=False)
 study.append('recheck.csv',dict(presolve=presolve,stage=2,**ss,reconstructed_W=rec['W'] if rec else None));print(presolve,W,rec,flush=True)
