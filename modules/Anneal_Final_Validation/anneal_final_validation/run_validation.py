from pathlib import Path
import numpy as np,pandas as pd,time,warnings,traceback,sys
from generator import generate,batch,Q
from path_model import solve_case as path
from position_model import solve_case as pos
from cooling_model import solve_case as coolsolve
warnings.filterwarnings('ignore',message='Unrecognized options detected')
R=Path(__file__).parent; D=R/'instances';D.mkdir(exist_ok=True)
def make(case,n,M,seed,s):
 rng=np.random.default_rng(seed+8000); lots=generate(n,.5,.2 if s=='homogeneous' else .4,0,seed,'closed' if s=='homogeneous' else 'open');lots['history']='not_completed'
 if s=='empirical':
  raw=pd.read_csv(R/'empirical_reference.csv');rows=[]
  for f in Q:
   pool=raw[raw.Temperature==f];total=0
   while total<n*25/2:
    x=pool.iloc[rng.integers(len(pool))];w=int(x.WorkQty);a=-int(x.age);i=len(rows)+1;total+=w
    rows.append(dict(parent=i,lot=f'{i}_sample',family=f,kind='sample',wafers=w,arrival=a,deadline=a+Q[f],available=True,pi_run=None,lag=None,history='unknown'))
  lots=pd.DataFrame(rows)
 elif s=='heterogeneous':
  mothers=set(lots.loc[(lots.kind=='mother') & lots.available,'parent']);ix=lots.index[(lots.kind=='pilot') & (lots.arrival<=-338) & lots.parent.isin(mothers)];selected=ix[rng.random(len(ix))<.65];lots.loc[selected,'available']=False;lots.loc[selected,'history']='pilot_completed_before_snapshot'
 f,b=batch(lots)
 if s=='heterogeneous':
  rows=[]
  for fam,fs in f.groupby('family'):
   fs=fs.sort_values(['deadline','wafers','foup'],ascending=[True,False,True]);j=0
   while j<len(fs):
    k=int(rng.choice([4,5,6],p=[.2,.4,.4]));z=fs.iloc[j:j+k];j+=k
    rows.append(dict(batch=len(rows)+1,family=fam,wafers=z.wafers.sum(),deadline=z.deadline.min(),foups=';'.join(map(str,z.foup))))
  b=pd.DataFrame(rows).sort_values(['family','deadline'],ascending=[False,True]).reset_index(drop=True)
 lm=lots.set_index('lot');fm=f.set_index('foup');seen=[];used=[]
 for x in f.itertuples():
  ids=x.lots.split(';');z=lm.loc[ids];seen+=ids;assert z.available.all() and (z.family==x.family).all() and z.wafers.sum()==x.wafers<=25 and z.deadline.min()==x.deadline
 for x in b.itertuples():
  ids=list(map(int,x.foups.split(';')));z=fm.loc[ids];used+=ids;assert len(ids)<=6 and (z.family==x.family).all() and z.wafers.sum()==x.wafers<=150 and z.deadline.min()==x.deadline
 assert sorted(seen)==sorted(lots[lots.available].lot) and sorted(used)==sorted(f.foup)
 for label,x in [('lots',lots),('foups',f),('batches',b)]:x.to_csv(D/f'{case}_{label}.csv',index=False)
 np.savetxt(D/f'{case}.txt',b[['deadline','wafers']].to_numpy(int),fmt='%d',header=f'{M} {(b.family==950).sum()} {(b.family==750).sum()}',comments='')
 return dict(case=case,scenario=s,seed=seed,machines=M,batches=len(b),wafers=int(b.wafers.sum()),foups=len(f),ready_lots=int(lots.available.sum()),pending_wafers=int(lots.loc[(lots.arrival>0),'wafers'].sum()),historical_pilot_wafers=int(lots.loc[lots.history=='pilot_completed_before_snapshot','wafers'].sum()),partial_batches=int((b.wafers<150).sum()),min_batch=int(b.wafers.min()),max_batch=int(b.wafers.max()),batch_cv=float(b.wafers.std(ddof=0)/b.wafers.mean()),capacity_verified=True)
def init():
 raw=pd.read_csv(R.parent/'anneal_factorial_output/reconstructed_lots.csv');raw['age']=((pd.Timestamp('2024-10-07')-pd.to_datetime(raw.Arrive_DT)).dt.total_seconds()/60).astype(int);raw[['Temperature','WorkQty','age']].to_csv(R/'empirical_reference.csv',index=False)
 cases=[make(f'{s}_{n}_s{seed}',n,M,seed,s) for n,M,seed in [(120,5,301),(144,6,302)] for s in ['homogeneous','empirical','heterogeneous']];pd.DataFrame(cases).to_csv(R/'instance_summary.csv',index=False)
 (R/'core_input.txt').write_text((R.parent/'anneal_final_ablation/core_input.txt').read_text())
def benchmark(rep,part):
 cases=pd.read_csv(R/'instance_summary.csv').to_dict('records');methods=[('M1',None,None),('M2',False,False),('M3',True,False),('M4',False,True),('M5',True,True)];rows=[]
 jobs=[(a,m,g,c) for a in cases for m,g,c in methods if (part=='all' or (m=='M1')==(part=='m1'))];np.random.default_rng(202600+rep).shuffle(jobs)
 for a,m,g,c in jobs:
  inp=D/(a['case']+'.txt');t=time.perf_counter()
  try:r=pos(inp) if m=='M1' else path(inp,g,c)
  except Exception as e:r={'error':repr(e),'traceback':traceback.format_exc()}
  rows.append(dict(**r,instance=a['case'],scenario=a['scenario'],rep=rep,method=m,wall_sec=time.perf_counter()-t));pd.DataFrame(rows).to_csv(R/f'benchmark_{rep}_{part}.csv',index=False);print(rep,a['case'],m,r.get('status_moves'),r.get('status_cost'),r.get('moves'),round(rows[-1]['wall_sec'],3),flush=True)
def cooling(d):
 rows=[];base=np.loadtxt(R/'core_input.txt',dtype=int,skiprows=1)
 for k in [0,3,4,7,13]:
  B=np.vstack([np.tile([2880,150],(20,1)),np.tile([800,150],(k,1))]);inp=D/f'analytic_c{d}_k{k}.txt';np.savetxt(inp,B,fmt='%d',header=f'5 20 {k}',comments='');r=coolsolve(inp,5,cool=d);bound=150*(20-(int(np.ceil(k/3)) if d>88 else 0));rows.append(dict(series='analytic',cool=d,low_batches=k,bound=bound,**r));print('cool',d,k,r.get('moves'),bound,flush=True);pd.DataFrame(rows).to_csv(R/f'cooling_{d}.csv',index=False)
 inp=D/f'core_c{d}.txt';np.savetxt(inp,base,fmt='%d',header='5 14 14',comments='');r=coolsolve(inp,5,cool=d);u=[int(np.ceil((base[14:,0]<=t).sum()/max(1,1+(int(t)-d)//338))) for t in base[14:,0] if t<1352+d];bound=150*(20-(max(u,default=0) if d>88 else 0));rows.append(dict(series='core',cool=d,low_batches=14,bound=bound,**r));pd.DataFrame(rows).to_csv(R/f'cooling_{d}.csv',index=False);print('core cooling',d,r.get('moves'),bound,flush=True)
if __name__=='__main__':
 if sys.argv[1]=='init':init()
 elif sys.argv[1]=='cool':cooling(int(sys.argv[2]))
 else:benchmark(int(sys.argv[1]),sys.argv[2])
