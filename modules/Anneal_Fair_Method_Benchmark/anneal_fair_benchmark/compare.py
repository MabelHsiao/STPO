from pathlib import Path
import numpy as np,pandas as pd,time,subprocess,sys
from scipy.optimize import linear_sum_assignment
from grouped_path_milp import solve_case as grouped
from ungrouped_path_milp import solve_case as ungrouped
R=Path(__file__).resolve().parent;P=338;T=1440
cases=['core','tight_60','loose_180','scaled_42','scaled_56','orders_500_m12','orders_1000_m24']
def read(inp):
 M,nh,nl=map(int,inp.read_text().splitlines()[0].split());B=np.loadtxt(inp,dtype=int,skiprows=1);return M,B[:,0],B[:,1],np.repeat([0,1],[nh,nl])
def rate(t):return 218 if t%1440<540 else 805 if 960<=t%1440<1320 else 502
def verify(inp,pat,edd=False):
 M,d,w,f=read(inp);N=len(d);a=[0]*M;old=[0]*M;slots=[];cost=0
 for ch in pat:
  j=min(range(M),key=lambda j:a[j]);ff=int(ch);h=a[j]+(0 if old[j]==ff else 103 if ff else 40);e=h+P;cost+=(2000 if ff else 27000)*sum(map(rate,range(a[j],h)))+9750*sum(map(rate,range(h,e)));slots.append((j,ff,h,e));a[j]=e;old[j]=ff
 assert len(slots)==N
 if edd:ii=np.array(sorted(range(N),key=lambda i:(d[i],f[i],i)));jj=np.arange(N)
 else:
  s=np.array(slots);mask=(f[:,None]==s[None,:,1])&(d[:,None]>=s[None,:,2]);score=np.where(mask,-w[:,None]*(s[None,:,3]<=T),np.inf);ii,jj=linear_sum_assignment(score)
 s=np.array(slots)[jj];assert (s[:,1]==f[ii]).all();return int(w[ii][s[:,3]<=T].sum()),cost,int(np.maximum(s[:,2]-d[ii],0).sum())
def append(file,rows):
 p=R/file;old=pd.read_csv(p,dtype={'pattern':str}) if p.exists() else pd.DataFrame();pd.concat([old,pd.DataFrame(rows)],ignore_index=True).to_csv(p,index=False)
if __name__=='__main__':
 for c in sys.argv[1:] or cases:
  inp=R/(c+'_input.txt');M,d,w,f=read(inp);print('START',c,flush=True)
  for meth,fun in [('Aggregated path MILP',grouped),('Ungrouped path MILP',ungrouped)]:
   for rep in range(1,4):
    st=time.perf_counter();a=fun(inp);a.update(method=meth,rep=rep,wall_sec=time.perf_counter()-st,proven=a.get('status_moves')==0 and a.get('status_cost')==0,instance=c);append('exact_runs.csv',[a]);print(meth,rep,a.get('moves'),a.get('cost'),a.get('wall_sec'),flush=True)
  for rep in range(1,4):
   st=time.perf_counter();out=subprocess.check_output([str(R/'tecs_bnb'),'4','1000000'],input=inp.read_text(),text=True).strip().split(',');m=int(out[8]);cost=int(out[9]);pattern=out[12];v=False
   if m>=0:vv,cc,vi=verify(inp,pattern);assert (vv,cc,vi)==(m,cost,0);v=True
   a=dict(instance=c,method='TECS-B&B',rep=rep,wall_sec=time.perf_counter()-st,search_sec=float(out[11]),nodes=int(out[2]),moves=m if v else None,cost=cost/6000000 if v else None,verified=v,proven_decoder=bool(int(out[1])),pattern=pattern);append('exact_runs.csv',[a]);print('bnb',rep,m,flush=True)
  st=time.perf_counter();out=subprocess.check_output([str(R/'heuristics'),'30'],input=inp.read_text(),text=True);results=[]
  for l in out.splitlines():
   method,seed,vi,m,cost,sec,pat=l.split(',');vi,m,cost=int(vi),int(m),int(cost);ok=False
   if vi==0:vv,cc,viol=verify(inp,pat,method=='EDD');assert (vv,cc,viol)==(m,cost,0);ok=True
   results.append(dict(instance=c,method=method,seed=int(seed),violation=vi,moves=m if ok else None,cost=cost/6000000 if ok else None,seconds=float(sec),verified=ok,pattern=pat))
  append('heuristic_runs.csv',results);print('heuristic',len(results),time.perf_counter()-st,flush=True)
