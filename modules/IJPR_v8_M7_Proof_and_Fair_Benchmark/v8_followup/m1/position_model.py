"""Machine/position-indexed state-transition MILP; no complete paths or path multiplicities."""
import numpy as np,time,pandas as pd
from scipy.optimize import milp,LinearConstraint,Bounds,linear_sum_assignment
from scipy.sparse import coo_matrix
from collections import defaultdict
P=338;T=1440

def solve_case(inp, fixed_w=None):
 t0=time.perf_counter();M,nh,nl=map(int,inp.read_text().splitlines()[0].split());B=np.loadtxt(inp,dtype=int,skiprows=1);D,W=B.T;F=np.repeat([0,1],[nh,nl]);N=len(D);end=int(max(D)+P)
 rates=np.array([218 if t%1440<540 else 805 if 960<=t%1440<1320 else 502 for t in range(end)]);pr=np.r_[0,np.cumsum(rates)]
 root=(0,0,0);layer={root};nodes={root};arcs=[];maxd=[max(D[F==g],default=-1) for g in (0,1)]
 while layer:
  nxt=set()
  for k,a,old in sorted(layer):
   for g in (0,1):
    h=a+(0 if old==g else 103 if g else 40);e=h+P
    if h>maxd[g]:continue
    dst=(k+1,e,g);c=((2000 if g else 27000)*int(pr[h]-pr[a])+9750*int(pr[e]-pr[h]))/6000000
    arcs.append(((k,a,old),dst,g,h,c));nxt.add(dst)
  nodes|=nxt;layer=nxt
 nodes=sorted(nodes);ub=[];ow=[];oc=[];ri=[];ci=[];val=[];lo=[];hi=[]
 def var(u=1,w=0,c=0):
  j=len(ub);ub.append(u);ow.append(w);oc.append(c);return j
 def row(entries,l=0,u=0):
  k=len(lo);lo.append(l);hi.append(u)
  for j,v in entries:
   if v:ri.append(k);ci.append(j);val.append(v)
 tau=var(end);br=defaultdict(list);machine_arcs=[];machine_stops=[];num_assign=0
 for m in range(M):
  bal=defaultdict(list);pos=defaultdict(list);stops=[];av=[]
  for n in nodes:
   v=var();bal[n].append((v,1));stops.append((v,n))
  for src,dst,g,h,c in arcs:
   v=var(c=c);av.append(v);bal[src].append((v,1));bal[dst].append((v,-1));pos[(src[0],g,h+P<=T)].append((v,h));row([(tau,1),(v,-src[1])],0,np.inf)
  for n in nodes:row(bal[n],int(n==root),int(n==root))
  row([(tau,1)]+[(v,-n[1]) for v,n in stops],-np.inf,0)
  for (k,g,early),vv in pos.items():
   xs=[];byd=defaultdict(list);minh=min(h for v,h in vv)
   for i in np.flatnonzero(F==g):
    if D[i]<minh:continue
    j=var(w=-int(W[i]) if early else 0);num_assign+=1;xs.append((j,1));br[int(i)].append((j,1));byd[int(D[i])].append(j)
   row(xs+[(v,-1) for v,h in vv])
   for dl in sorted(byd):
    if any(h>dl for v,h in vv):row([(j,1) for dd,jj in byd.items() if dd<=dl for j in jj]+[(v,-1) for v,h in vv if h<=dl],-np.inf,0)
  machine_arcs.append(av);machine_stops.append(stops)
 for i in range(N):row(br[i],1,1)
 for m in range(M-1):row([(v,n[1]) for v,n in machine_stops[m]]+[(v,-n[1]) for v,n in machine_stops[m+1]],0,np.inf)
 mat=coo_matrix((val,(ri,ci)),shape=(len(lo),len(ub))).tocsc();con=LinearConstraint(mat,lo,hi);bounds=Bounds(0,ub);ow=np.array(ow);oc=np.array(oc);integ=np.ones(len(ub))
 info=dict(case=inp.stem,machines=M,batches=N,integer_vars=len(ub),assignment_vars=num_assign,state_arcs=len(arcs),positions=max(n[0] for n in nodes),build_sec=time.perf_counter()-t0)
 def run(c,cs):
  t=time.perf_counter();r=milp(c,integrality=integ,bounds=bounds,constraints=cs,options={'time_limit':5,'mip_rel_gap':0,'threads':1,'random_seed':0});return r,time.perf_counter()-t
 def verify(r,tag):
  if r.x is None:return
  slots=[];ends=[];lasts=[];cost=0
  for m,av in enumerate(machine_arcs):
   path=sorted([arc for v,arc in zip(av,arcs) if r.x[v]>.5]);a=0;old=0;last=0
   for src,dst,g,h,c in path:
    last=a;assert h==a+(0 if old==g else 103 if g else 40);e=h+P
    cost+=((2000 if g else 27000)*int(rates[a:h].sum())+9750*int(rates[h:e].sum()))/6000000;slots.append((m,g,h,e));a=e;old=g
   ends.append(a);lasts.append(last)
  assert len(slots)==N and max(lasts)<=min(ends)
  A=np.array(slots);allowed=(F[:,None]==A[None,:,1])&(D[:,None]>=A[None,:,2]);score=np.where(allowed,-W[:,None]*(A[None,:,3]<=T),np.inf);ii,jj=linear_sum_assignment(score);moves=int(-score[ii,jj].sum());info[tag+'_verified']=True;info[tag+'_verified_moves']=moves;info[tag+'_verified_cost']=cost
  if tag=='stage2':assert moves==info['moves'] and abs(cost-r.fun)<1e-5
  pd.DataFrame([(i,*A[j],W[i],D[i]) for i,j in zip(ii,jj)],columns=['batch','machine','family','start','end','wafers','deadline']).to_csv(inp.parent/(inp.stem+'_M1_'+tag+'.csv'),index=False)
 if fixed_w is None:
  r,t=run(ow,[con]);info.update(status_moves=int(r.status),moves_sec=t,moves_inc=None if r.fun is None else -r.fun,moves_bound=getattr(r,'mip_dual_bound',None));verify(r,'stage1')
  if r.status!=0:return info
  w=round(-r.fun)
 else:w=int(fixed_w)
 s,t=run(oc,[con,LinearConstraint(ow,-w,-w)]);info.update(status_cost=int(s.status),cost_sec=t,moves=w,cost_inc=s.fun,cost_bound=getattr(s,'mip_dual_bound',None));verify(s,'stage2')
 if s.status==0:info.update(cost=info['stage2_verified_cost'],verified=True)
 return info
