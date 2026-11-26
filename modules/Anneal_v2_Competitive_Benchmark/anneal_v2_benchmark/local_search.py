import arc,numpy as np,pandas as pd,time
from scipy.optimize import linear_sum_assignment
R=arc.R

def solve(path,H):
 M,D,w,f=arc.load(path);N=len(D);initial=[0]*H+[1]*(M-H);pref=np.r_[0,np.cumsum([arc.rate(t) for t in range(N*441+1)])];seq=list(f[np.lexsort((np.arange(N),f,D))]);evaluations=0;start=time.perf_counter()
 def eval(s):
  nonlocal evaluations
  evaluations+=1;av=[0]*M;st=initial.copy();paths=[[] for _ in av];slots=[];cost=0
  for g in s:
   m=min(range(M),key=lambda j:(av[j],j));t=av[m];h=t+arc.dt(st[m],g);e=h+338;cost+=(2000 if g else 27000)*int(pref[h]-pref[t])+9750*int(pref[e]-pref[h]);av[m]=e;st[m]=g;paths[m].append((g,h));slots.append((g,h,e))
  a=np.array(slots);ok=(f[:,None]==a[None,:,0])&(D[:,None]>=a[None,:,1]);score=np.where(ok,-w[:,None]*(a[None,:,2]<=1440),np.inf)
  try:i,j=linear_sum_assignment(score)
  except ValueError:return None,paths
  return (int(score[i,j].sum()),cost),paths
 best,paths=eval(seq);assert best is not None;passes=0
 for k in range(5):
  changed=False;passes+=1
  for i in range(N-1):
   j=next((j for j in range(i+1,N) if seq[j]!=seq[i]),None)
   if j is None:continue
   candidate=seq.copy();candidate[i],candidate[j]=candidate[j],candidate[i];v,p=eval(candidate)
   if v is not None and v<best:seq,best,paths=candidate,v,p;changed=True
  if not changed:break
 rec,rows=arc.verify(paths,D,w,f,initial);assert rec['verified'] and rec['moves']==-best[0] and abs(rec['cost']-best[1]/arc.DEN)<1e-6
 rec.update(case=path.stem,initial_high=H,method='EDD-OA-LS',evaluations=evaluations,passes=passes,wall_sec=time.perf_counter()-start);pd.DataFrame(rows).to_csv(R/'schedules'/f'{path.stem}_H{H}_EDD-OA-LS.csv',index=False);return rec
if __name__=='__main__':
 out=[]
 for r in pd.read_csv(R/'cases.csv').query('suite!="large"').itertuples():
  a=solve(R/'inputs'/f'{r.case}.txt',int(r.initial_high));out.append(a);print(a['case'],a['initial_high'],a['moves'],a['cost'],a['evaluations'],round(a['wall_sec'],3),flush=True)
 pd.DataFrame(out).to_csv(R/'local_search_results.csv',index=False)
