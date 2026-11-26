from pathlib import Path
import numpy as np, pandas as pd, shutil, warnings
from cooling_power_model import solve_case
warnings.filterwarnings('ignore', message='Unrecognized options')
R=Path(__file__).resolve().parent
base=R/'core_input.txt'
B=np.loadtxt(base,skiprows=1,dtype=int);fam=np.repeat([950,750],14)
# EDD matches original fixed-batch reference, fixed machine tie order, no idling.
free=[0]*5;old=[950]*5;rows=[]
for i in np.argsort(B[:,0],kind='stable'):
 m=min(range(5),key=free.__getitem__);s=free[m];h=s+(0 if old[m]==fam[i] else 103 if fam[i]==750 else 40);e=h+338;rows.append([i,m+1,fam[i],B[i,0],B[i,1],h,e]);free[m]=e;old[m]=fam[i]
cols=['batch_index','machine','temperature','deadline','wafers','process_start','end'];edd=pd.DataFrame(rows,columns=cols)
edd.to_csv(R/'edd_schedule.csv',index=False)
def evaluate(df,powers):
 ph,pc,pp=powers;stats=[0,0,0];counts=[0,0];ends=[];last=[];df=df.sort_values('batch_index');assert df.batch_index.tolist()==list(range(len(B)));assert np.array_equal(df.deadline,B[:,0]);assert np.array_equal(df.wafers,B[:,1]);assert np.array_equal(df.temperature,fam)
 assert (df.process_start<=df.deadline).all() and (df.end-df.process_start==338).all()
 def rate(a,b):return sum(218 if t%1440<540 else 805 if 960<=t%1440<1320 else 502 for t in range(a,b))/6000
 for m in range(1,6):
  a=0;old=950;l=0
  for x in df[df.machine==m].sort_values('process_start').itertuples():
   d=0 if old==x.temperature else 103 if x.temperature==750 else 40;assert x.process_start==a+d;l=a
   if d: j=int(x.temperature==750);stats[j]+=rate(a,x.process_start);counts[j]+=1
   stats[2]+=rate(x.process_start,x.end);a=x.end;old=x.temperature
  ends.append(a);last.append(l)
 assert max(last)<=min(ends)
 return dict(moves=int(df.loc[df.end<=1440,'wafers'].sum()),cost=float(np.dot(powers,stats)),heat_count=counts[0],cool_count=counts[1],heat_exposure=stats[0],cool_exposure=stats[1],process_exposure=stats[2],min_slack=int((df.deadline-df.process_start).min()))
scenarios=[('reference',(27,2,9.75)),('heat_low',(21.6,2,9.75)),('heat_high',(32.4,2,9.75)),('cool_low',(27,1.6,9.75)),('cool_high',(27,2.4,9.75)),('process_low',(27,2,7.8)),('process_high',(27,2,11.7))]
out=[];nominal=None
for name,p in scenarios:
 inp=R/(name+'.txt');shutil.copyfile(base,inp);r=solve_case(inp,integer_assignment=True,powers=p);assert r['status_moves']==r['status_cost']==0,r
 sched=pd.read_csv(R/(name+'_h5_b0_assignment.csv'));v=evaluate(sched,p);assert v['moves']==r['moves'] and abs(v['cost']-r['cost'])<1e-5
 if nominal is None:nominal=sched.copy()
 e=evaluate(edd,p);n=evaluate(nominal,p);out.append(dict(scenario=name,heat_kw=p[0],cool_kw=p[1],process_kw=p[2],**v,edd_moves=e['moves'],edd_cost=e['cost'],saving_pct=100*(1-v['cost']/e['cost']),nominal_schedule_cost=n['cost'],nominal_regret=n['cost']-v['cost'],status_moves=r['status_moves'],status_cost=r['status_cost'],gap_moves=r['gap_moves'],gap_cost=r['gap_cost'],verified=True))
 print(name,v['moves'],v['cost'],e['cost'],n['cost'],flush=True)
pd.DataFrame(out).to_csv(R/'energy_sensitivity.csv',index=False)
