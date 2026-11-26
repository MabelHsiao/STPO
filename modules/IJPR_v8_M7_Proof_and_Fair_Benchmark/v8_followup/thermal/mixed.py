from pathlib import Path
import study,arc,pandas as pd
from scipy.optimize import LinearConstraint
R=Path(__file__).resolve().parent;study.P=arc.P=338
for H in range(6):
 for model in ('M6','M7'):
  m=study.build(R/'I1.txt',model,initial_high=H);r,s=study.solve(m,'cbc',m['ow'],limit=15);study.append('mixed_stages.csv',dict(H=H,model=model,stage=1,**s));assert s['certified'];W=round(-r.fun);rr,ss=study.solve(m,'cbc',m['oc'],[LinearConstraint(m['ow'],-W,-W)],limit=15);study.append('mixed_stages.csv',dict(H=H,model=model,stage=2,**ss));assert ss['certified'];rec,rows=study.reconstruct(m,rr);assert rec['W']==W;pd.DataFrame(rows).to_csv(R/'schedules'/f'mixed_H{H}_{model}.csv',index=False);study.append('mixed.csv',dict(H=H,L=5-H,model=model,**rec));print(H,model,W,rec['C'],flush=True)
