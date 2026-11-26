from pathlib import Path
from collections import defaultdict,Counter
import time,heapq,sys,csv,math
import numpy as np,pandas as pd
from scipy.optimize import milp,Bounds,LinearConstraint,linear_sum_assignment
from scipy.sparse import coo_matrix
import arc,cbc_backend
R=Path(__file__).resolve().parent; P=338; T=1440

def build(path,model,initial_high=None):
 start=time.perf_counter();M,D,w,f=arc.load(path);N=len(D);initial=[0]*(M if initial_high is None else initial_high)+[1]*(0 if initial_high is None else M-initial_high);roots=Counter((0,g) for g in initial)
 maxd={g:max(D[f==g],default=-1) for g in (0,1)};pref=np.r_[0,np.cumsum([arc.rate(t) for t in range(int(max(D)+P))])];nodes=set(roots);todo=list(nodes);arcs=[]
 while todo:
  v=todo.pop();t,old=v
  for g in (0,1):
   h=t+arc.dt(old,g);e=h+P
   if h>maxd[g]:continue
   power=2000 if g else 27000;c=power*(pref[h]-pref[t])+9750*(pref[e]-pref[h]);en=power*(h-t)+9750*P
   assert c%250==en%250==0
   dest=(e,g);arcs.append((v,dest,(g,h),int(c//250),int(en//250)))
   if dest not in nodes:nodes.add(dest);todo.append(dest)
 nodes=sorted(nodes);arcs.sort();slots=sorted({a[2] for a in arcs});groups=defaultdict(list)
 for i in range(N):groups[(int(w[i]),int(f[i]),tuple(s for s in slots if s[0]==f[i] and s[1]<=D[i]))].append(i)
 lo=[];hi=[];ub=[];it=[];ow=[];oc=[];oe=[];ri=[];ci=[];val=[]
 def var(u,ii=1,c=0,e=0,ww=0):
  j=len(ub);ub.append(u);it.append(ii);ow.append(ww);oc.append(c);oe.append(e);return j
 def row(l,u):i=len(lo);lo.append(l);hi.append(u);return i
 def ent(i,j,v):ri.append(i);ci.append(j);val.append(v)
 def con(es,l,u):
  i=row(l,u)
  for j,v in es:ent(i,j,v)
 nr={v:row(roots[v],roots[v]) for v in nodes};sr={s:row(0,0) for s in slots} if model=='M6' else {};avars=[];tv={};by_start=defaultdict(list);by_stop=defaultdict(list);out=defaultdict(list);by_slot=defaultdict(list)
 for v,dest,s,c,e in arcs:
  j=var(M,c=c,e=e);avars.append(j);ent(nr[v],j,1);ent(nr[dest],j,-1);by_start[v[0]].append(j);out[v].append((j,dest,s));by_slot[s].append(j)
  if model=='M6':ent(sr[s],j,-1)
 for v in nodes:
  j=var(M);tv[v]=j;ent(nr[v],j,1);by_stop[v[0]].append(j)
 times=sorted({v[0] for v in nodes});cut={t:var(1) for t in times};con([(cut[0],1)],1,1)
 for t,u in zip(times,times[1:]):con([(cut[t],1),(cut[u],-1)],0,np.inf)
 for k,t in enumerate(times):
  if by_start[t]:con([(j,1) for j in by_start[t]]+[(cut[t],-M)],-np.inf,0)
  if k+1<len(times):con([(j,1) for j in by_stop[t]]+[(cut[times[k+1]],M)],-np.inf,M)
 base=len(ub)
 if model=='M6':
  for (weight,g,eligible),ids in groups.items():
   gr=row(len(ids),len(ids))
   for s in eligible:
    j=var(len(ids),ii=0,ww=-weight if s[1]+P<=T else 0);ent(gr,j,1);ent(sr[s],j,1)
 else:
  for g in (0,1):
   group=[]
   for (weight,gg,eligible),ids in groups.items():
    if g!=gg:continue
    d=max((s[1] for s in eligible),default=-1);z=var(len(ids),ii=0,ww=-weight);group.append((d,z,len(ids)))
   family=[s for s in slots if s[0]==g]
   con([(j,1) for s in family for j in by_slot[s]],int(sum(f==g)),int(sum(f==g)))
   for d in sorted({a[0] for a in group}):
    selected=[(z,n) for dd,z,n in group if dd<=d]
    early=[(j,-1) for s in family if s[1]<=d and s[1]+P<=T for j in by_slot[s]];late=[(j,-1) for s in family if s[1]<=d and s[1]+P>T for j in by_slot[s]]
    con([(z,1) for z,n in selected]+early,-np.inf,0);con([(z,-1) for z,n in selected]+late,-np.inf,-sum(n for z,n in selected))
 mat=coo_matrix((val,(ri,ci)),shape=(len(lo),len(ub))).tocsc();cons=LinearConstraint(mat,lo,hi);bounds=Bounds(0,ub)
 return dict(path=path,model=model,M=M,D=D,w=w,f=f,N=N,initial=initial,avars=avars,tv=tv,out=out,ow=np.array(ow),oc=np.array(oc),oe=np.array(oe),it=np.array(it),cons=cons,bounds=bounds,build_sec=time.perf_counter()-start,vars=len(ub),integer=sum(it),assign=len(ub)-base,rows=len(lo),nnz=mat.nnz,groups=len(groups))

def solve(m,solver,c,extra=(),limit=20,presolve=True):
 start=time.perf_counter();method=milp if solver=='highs' else cbc_backend.milp
 r=method(c,integrality=m['it'],bounds=m['bounds'],constraints=[m['cons'],*extra],options=dict(time_limit=limit,mip_rel_gap=0,mip_abs_gap=0,threads=1,random_seed=0,presolve=presolve));elapsed=time.perf_counter()-start
 b=getattr(r,'mip_dual_bound',None);good=r.status==0 and r.fun is not None and b is not None and abs(r.fun-b)<1e-4
 if r.x is not None:
  for co in [m['cons'],*extra]:
   ax=co.A@r.x;assert max(np.max(co.lb-ax),np.max(ax-co.ub))<1e-4
  assert np.max(abs(r.x[m['it']!=0]-np.rint(r.x[m['it']!=0])))<1e-4
 return r,dict(status=r.status,inc=r.fun,bound=b,sec=elapsed,certified=bool(good),nodes=getattr(r,'mip_node_count',None))

def reconstruct(m,r):
 x=np.rint(r.x).astype(int);slots=[];paths=[]
 for i,g in enumerate(m['initial']):
  v=(0,g);ss=[]
  while True:
   if x[m['tv'][v]]>0:x[m['tv'][v]]-=1;break
   j,dest,s=next((j,dest,s) for j,dest,s in m['out'][v] if x[j]>0);x[j]-=1;ss.append(s);slots.append((i,s[0],s[1],s[1]+P));v=dest
  paths.append(ss)
 assert all(x[j]==0 for j in m['avars']+list(m['tv'].values())) and len(slots)==m['N']
 D,w,f=m['D'],m['w'],m['f'];t0=time.perf_counter();assigned=[None]*len(slots)
 for g in (0,1):
  ids=sorted(np.flatnonzero(f==g),key=lambda i:(-D[i],i));js=sorted([j for j,s in enumerate(slots) if s[1]==g],key=lambda j:(-slots[j][2],j));assert len(ids)==len(js);heap=[];k=0
  for j in js:
   h=slots[j][2]
   while k<len(ids) and D[ids[k]]>=h:
    i=ids[k];heapq.heappush(heap,(int(w[i]),int(i)));k+=1
   assert heap;assigned[j]=heapq.heappop(heap)[1]
 heap_sec=time.perf_counter()-t0;t0=time.perf_counter();rec,rows=arc.verify(paths,D,w,f,m['initial']);dense_sec=time.perf_counter()-t0;assert rec['verified']
 C=E=W=0;seen=set();output=[];prev={i:(0,g) for i,g in enumerate(m['initial'])};starts={i:0 for i in prev}
 for j,i in enumerate(assigned):
  machine,g,h,e=slots[j];t,old=prev[machine];dt=0 if old==g else 103 if g==1 else 40;assert i not in seen and g==f[i] and h<=D[i] and h==t+dt and e==h+P;seen.add(i);power=2000 if g else 27000;C+=power*sum(arc.rate(k) for k in range(t,h))+9750*sum(arc.rate(k) for k in range(h,e));E+=power*(h-t)+9750*(e-h);W+=int(w[i])*(e<=T);prev[machine]=(e,g);starts[machine]=t
  output.append(dict(batch=i,machine=machine+1,family=g,deadline=int(D[i]),wafers=int(w[i]),trackin=h,completion=e))
 assert seen==set(range(m['N'])) and max(starts.values())<=min(t for t,g in prev.values()) and W==rec['moves']
 assert C//250==round(m['oc']@r.x) and E//250==round(m['oe']@r.x)
 return dict(W=W,C_num=C,C=C/6000000,E_num=E,E=E/60000,heap_sec=heap_sec,dense_verify_sec=dense_sec,verified=True),output

def bound(m):
 M=m['M'];q=T//P;r=T-q*P;Ks=[];D=m['D'];f=m['f'];w=m['w'];H=m['initial'].count(0);L=M-H
 for g,d,compat,opp in [(1,103,L,H),(0,40,H,L)]:
  req=0
  for t in sorted(set(D[f==g])):
   u0=max(0,1+(int(t))//P);ud=max(0,1+(int(t)-d)//P);N=int(((f==g)&(D<=t)).sum());res=max(0,N-compat*u0)
   if N>compat*u0+opp*ud:return None
   if t<q*P+d and res:req=max(req,math.ceil(res/ud))
  Ks.append(req)
 B=min(len(D),M*q-Ks[0]*(103>r)-Ks[1]*(40>r));return Ks[0],Ks[1],B,int(sum(sorted(w,reverse=True)[:B]))

def append(file,row):
 file=R/file;exists=file.exists()
 with file.open('a',newline='') as h:
  writer=csv.DictWriter(h,fieldnames=list(row));
  if not exists:writer.writeheader()
  writer.writerow(row)

def run_case(case,model,solver,ablate=False,limit=20,presolve=True):
 m=build(R/'inputs'/f'{case}.txt',model);b=bound(m);tag=f'{case}_{model}_{solver}';print(tag,m['vars'],b,flush=True)
 def run(label,c,extra=()):
  r,s=solve(m,solver,c,extra,limit,presolve);append('stages.csv',dict(case=case,model=model,solver=solver,stage=label,**s,presolve=presolve));return r,s
 r,s=run('W',m['ow']);
 if not s['certified']:return
 W=round(-r.fun);assert b is None or W<=b[-1];fixed=LinearConstraint(m['ow'],-W,-W)
 rr,ss=run('TOU_min',m['oc'],[fixed])
 if ss['certified']:
  rec,rows=reconstruct(m,rr);assert rec['W']==W;pd.DataFrame(rows).to_csv(R/'schedules'/f'{tag}_TOU_min.csv',index=False);append('results.csv',dict(case=case,model=model,solver=solver,stage='TOU_min',N=m['N'],M=m['M'],variables=m['vars'],integer=m['integer'],assignment=m['assign'],constraints=m['rows'],nnz=m['nnz'],groups=m['groups'],build_sec=m['build_sec'],solve_sec=s['sec']+ss['sec'],Kc=b[0] if b else None,Kh=b[1] if b else None,upper=b[-1] if b else None,**rec,presolve=presolve));print('TOU_min',rec['W'],rec['C'],flush=True)
 if not ablate:return
 rE,sE=run('energy_min',m['oe'],[fixed]);
 if not sE['certified']:return
 Emin=round(rE.fun);efixed=LinearConstraint(m['oe'],Emin,Emin)
 for label,obj,extras in [('W_maxcost',-m['oc'],[fixed]),('E_mincost',m['oc'],[fixed,efixed]),('E_maxcost',-m['oc'],[fixed,efixed])]:
  rr,ss=run(label,obj,extras)
  if not ss['certified']:continue
  rec,rows=reconstruct(m,rr);assert rec['W']==W;pd.DataFrame(rows).to_csv(R/'schedules'/f'{tag}_{label}.csv',index=False);append('ablation.csv',dict(case=case,model=model,solver=solver,stage=label,Emin=Emin/240,**rec,presolve=presolve));print(label,rec['W'],rec['C'],rec['E'],flush=True)
if __name__=='__main__':
 mode=sys.argv[1]
 if mode=='core':
  for i in range(1,8):
   for solver in ['cbc','highs']:
    run_case(f'I{i}','M7',solver,ablate=(solver=='cbc'))
  run_case('I3','M7','highs',presolve=False)
  for i in range(1,8):run_case(f'I{i}','M6','cbc',ablate=True)
 elif mode=='scale':
  for n in [448,896,1792]:
   for structure in ['het','hom']:
    for seed in range(1,6):
     case=f'large_{n}_{seed}_{structure}'
     for model in ['M6','M7']:run_case(case,model,'highs',limit=15)
