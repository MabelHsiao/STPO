from pathlib import Path
from collections import defaultdict, Counter
import numpy as np,pandas as pd,time,warnings
from scipy.optimize import milp,LinearConstraint,Bounds,linear_sum_assignment
from scipy.sparse import coo_matrix
warnings.filterwarnings('ignore',message='Unrecognized options detected')
R=Path(__file__).resolve().parent;P=338;T=1440;DEN=6000000

def dt(f,g):return 0 if f==g else 103 if g==1 else 40

def load(path):
 M,nh,nl=map(int,path.read_text().splitlines()[0].split());B=np.loadtxt(path,dtype=int,skiprows=1,ndmin=2);return M,B[:,0],B[:,1],np.repeat([0,1],[nh,nl])

def rate(t):return 218 if t%1440<540 else 805 if 960<=t%1440<1320 else 502

def verify(paths,D,w,f,initial,assigned=None):
 slots=[];end=[];last=[];cost=0
 for m,path in enumerate(paths):
  t=0;old=initial[m];L=0
  for g,h in path:
   L=t;assert h==t+dt(old,g);e=h+P;cost+=(2000 if g else 27000)*sum(rate(x) for x in range(t,h))+9750*sum(rate(x) for x in range(h,e));slots.append((m,g,h,e));t=e;old=g
  end.append(t);last.append(L)
 assert len(slots)==len(D) and len(paths)==len(initial) and max(last)<=min(end)
 a=np.array(slots);allowed=(f[:,None]==a[None,:,1])&(D[:,None]>=a[None,:,2]);score=np.where(allowed,-w[:,None]*(a[None,:,3]<=T),np.inf)
 if assigned is None:
  try:ii,jj=linear_sum_assignment(score)
  except ValueError:return None,None
 else:ii=np.array(assigned);jj=np.arange(len(ii))
 assert len(set(ii))==len(D) and len(set(jj))==len(D)
 late=int((~allowed[ii,jj]).sum());moves=int(w[ii][a[jj,3]<=T].sum());slack=int(min(D[ii]-a[jj,2]));rows=[dict(batch=int(i),machine=int(a[j,0])+1,family=int(f[i]),deadline=int(D[i]),wafers=int(w[i]),trackin=int(a[j,2]),completion=int(a[j,3])) for i,j in zip(ii,jj)]
 return dict(moves=moves,cost=cost/DEN,late_batches=late,min_slack=slack,verified=late==0),rows

def dispatch(path,MH,rule):
 M,D,w,f=load(path);initial=[0]*MH+[1]*(M-MH);av=[0]*M;state=initial.copy();paths=[[] for _ in av];ids=[[] for _ in av];remaining=set(range(len(D)));start=time.perf_counter()
 while remaining:
  m=min(range(M),key=lambda j:(av[j],j));t=av[m]
  def key(i):
   d=dt(state[m],f[i]);sl=int(D[i])-t-d
   if rule=='EDD':return (D[i],f[i],i)
   if rule=='SA-EDD':return (sl<0,D[i]+d,D[i],f[i],i)
   if rule=='MS':return (sl<0,sl,D[i],f[i],i)
   if rule=='Family-first':return (sl<0,d,D[i],f[i],i)
  i=min(remaining,key=key);g=int(f[i]);h=t+dt(state[m],g);paths[m].append((g,h));ids[m].append(i);remaining.remove(i);av[m]=h+P;state[m]=g
 raw,rows=verify(paths,D,w,f,initial,[i for a in ids for i in a]);raw.update(method=rule,assignment='direct',wall_sec=time.perf_counter()-start)
 repaired,rs=verify(paths,D,w,f,initial)
 if repaired is None:repaired=dict(moves=None,cost=None,late_batches=None,min_slack=None,verified=False)
 repaired.update(method=rule,assignment='optimal_on_fixed_paths',wall_sec=time.perf_counter()-start)
 for rec,sched in [(raw,rows),(repaired,rs)]:
  rec.update(case=path.stem,initial_high=MH)
  if sched:pd.DataFrame(sched).to_csv(R/'schedules'/f'{path.stem}_H{MH}_{rule}_{rec["assignment"]}.csv',index=False)
 return [raw,repaired]

def solve(path,MH,limit=15,presolve=True):
 start=time.perf_counter();M,D,w,f=load(path);N=len(D);initial=[0]*MH+[1]*(M-MH);end=int(max(D)+P);pref=np.r_[0,np.cumsum([rate(t) for t in range(end)])];maxd={g:max(D[f==g],default=-1) for g in (0,1)};roots=Counter((0,g) for g in initial)
 def cc(t,g,h):return int((2000 if g else 27000)*(pref[h]-pref[t])+9750*(pref[h+P]-pref[h]))
 arcs=[];nodes=set(roots);todo=list(nodes)
 while todo:
  v=todo.pop();t,old=v
  for g in (0,1):
   h=t+dt(old,g);e=h+P
   if h>maxd[g]:continue
   dest=(e,g);arcs.append((v,dest,(g,h),cc(t,g,h)))
   if dest not in nodes:nodes.add(dest);todo.append(dest)
 nodes=sorted(nodes);arcs.sort();slots=sorted({a[2] for a in arcs});groups=defaultdict(list)
 for i in range(N):groups[(int(w[i]),tuple(s for s in slots if s[0]==f[i] and s[1]<=D[i]))].append(i)
 lo=[];hi=[];ub=[];integ=[];ow=[];oc=[];ri=[];ci=[];val=[]
 def var(u,it=1,c=0,ww=0):
  j=len(ub);ub.append(u);integ.append(it);oc.append(c);ow.append(ww);return j
 def row(l,u):i=len(lo);lo.append(l);hi.append(u);return i
 def ent(i,j,v):ri.append(i);ci.append(j);val.append(v)
 def constraint(entries,l,u):
  i=row(l,u)
  for j,v in entries:ent(i,j,v)
 sr={s:row(0,0) for s in slots};nr={v:row(roots[v],roots[v]) for v in nodes};avars=[];tv={};by_start=defaultdict(list);by_stop=defaultdict(list);out=defaultdict(list)
 for v,dest,s,c in arcs:
  j=var(M,c=c/DEN);avars.append(j);ent(nr[v],j,1);ent(nr[dest],j,-1);ent(sr[s],j,-1);by_start[v[0]].append(j);out[v].append((j,dest,s))
 for v in nodes:
  j=var(M);tv[v]=j;ent(nr[v],j,1);by_stop[v[0]].append(j)
 times=sorted({v[0] for v in nodes});cut={t:var(1) for t in times};constraint([(cut[0],1)],1,1)
 for t,u in zip(times,times[1:]):constraint([(cut[t],1),(cut[u],-1)],0,np.inf)
 for k,t in enumerate(times):
  if by_start[t]:constraint([(j,1) for j in by_start[t]]+[(cut[t],-M)],-np.inf,0)
  if k+1<len(times):constraint([(j,1) for j in by_stop[t]]+[(cut[times[k+1]],M)],-np.inf,M)
 assign=0
 for (weight,eligible),ids in groups.items():
  gr=row(len(ids),len(ids))
  for s in eligible:
   j=var(len(ids),it=0,ww=-weight if s[1]+P<=T else 0);ent(gr,j,1);ent(sr[s],j,1);assign+=1
 mat=coo_matrix((val,(ri,ci)),shape=(len(lo),len(ub))).tocsc();con=LinearConstraint(mat,lo,hi);bounds=Bounds(0,ub);ow=np.array(ow);oc=np.array(oc);integ=np.array(integ)
 info=dict(case=path.stem,initial_high=MH,method='M6',machines=M,batches=N,nodes=len(nodes),arcs=len(arcs),cut_vars=len(times),slots=len(slots),groups=len(groups),assignment_vars=assign,integer_vars=int(integ.sum()),total_vars=len(ub),constraints=len(lo),build_sec=time.perf_counter()-start,presolve=presolve)
 def run(c,cs):return milp(c,integrality=integ,bounds=bounds,constraints=cs,options=dict(time_limit=limit,mip_rel_gap=0,threads=1,random_seed=0,presolve=presolve))
 t=time.perf_counter();res=run(ow,[con]);info.update(status_moves=res.status,moves_sec=time.perf_counter()-t,moves_inc=None if res.fun is None else -res.fun,moves_bound=getattr(res,'mip_dual_bound',None))
 if res.status==0:
  W=round(-res.fun);t=time.perf_counter();r=run(oc,[con,LinearConstraint(ow,-W,-W)]);info.update(status_cost=r.status,cost_sec=time.perf_counter()-t,moves=W,cost_inc=r.fun,cost_bound=getattr(r,'mip_dual_bound',None))
  if r.status==0:
   phys=[];x=np.rint(r.x).astype(int);assert all(abs(r.x[j]-x[j])<1e-4 for j in avars+list(tv.values()))
   for g in initial:
    v=(0,g);ss=[]
    while True:
     if x[tv[v]]>0:x[tv[v]]-=1;break
     j,dest,s=next((j,dest,s) for j,dest,s in out[v] if x[j]>0);x[j]-=1;ss.append(s);v=dest
    phys.append(ss)
   assert all(x[j]==0 for j in avars+list(tv.values()))
   rec,rows=verify(phys,D,w,f,initial);assert rec and rec['verified'] and rec['moves']==W and abs(rec['cost']-r.fun)<1e-5,(info,rec)
   info.update(rec);pd.DataFrame(rows).to_csv(R/'schedules'/f'{path.stem}_H{MH}_M6.csv',index=False)
 info['wall_sec']=time.perf_counter()-start;return info
