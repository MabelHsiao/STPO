import arc,pandas as pd,numpy as np
from pathlib import Path
R=arc.R;b=pd.read_csv(R/'base_exact.csv');l=pd.read_csv(R/'large_corrected.csv');meta=pd.read_csv(R/'cases.csv');out=[]
for r in pd.concat([b,l],ignore_index=True).itertuples():
 p=R/'inputs'/f'{r.case}.txt';M,D,w,f=arc.load(p);H=int(r.initial_high)
 if r.method=='M6':
  a=pd.read_csv(R/'schedules'/f'{r.case}_H{H}_M6.csv');a=a.rename(columns={'batch':'batch_index','trackin':'process_start','completion':'end'});a['temperature']=a.family.map({0:950,1:750})
 else:
  tag={'M2':'0_0','M3':'1_0','M5':'1_1'}[r.method];a=pd.read_csv(R/f'{r.case}_{tag}_assignment.csv')
 assert sorted(a.batch_index)==list(range(len(D)))
 ends=[];lasts=[];cost=0;W=0;slack=10**9
 for m in range(1,M+1):
  t=0;old=0 if m<=H else 1;L=0
  for z in a[a.machine==m].sort_values('process_start').itertuples():
   i=int(z.batch_index);g=0 if z.temperature==950 else 1;h=int(z.process_start);e=int(z.end);L=t;assert f[i]==g and int(z.wafers)==w[i] and int(z.deadline)==D[i] and h<=D[i] and h==t+arc.dt(old,g) and e==h+338
   cost+=(2000 if g else 27000)*sum(arc.rate(x) for x in range(t,h))+9750*sum(arc.rate(x) for x in range(h,e));W+=int(w[i]) if e<=1440 else 0;slack=min(slack,int(D[i])-h);old=g;t=e
  ends.append(t);lasts.append(L)
 assert max(lasts)<=min(ends) and W==r.moves and abs(cost/arc.DEN-r.cost)<1e-5,(r.case,r.method,W,r.moves,cost/arc.DEN,r.cost)
 out.append(dict(case=r.case,initial_high=H,method=r.method,moves=W,cost=cost/arc.DEN,min_slack=slack,verified=True))
pd.DataFrame(out).to_csv(R/'saved_schedule_audit.csv',index=False);print('saved schedules verified:',len(out))
