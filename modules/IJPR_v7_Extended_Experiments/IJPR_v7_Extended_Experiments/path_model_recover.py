"""Exact aggregated path MILP for fixed batches, static WIP, identical initially high-temperature machines, work-conserving policy. Two lexicographic stages. Grouped assignment is continuous; integral assignment reconstructed for selected paths."""
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from scipy.optimize import milp, LinearConstraint, Bounds, linear_sum_assignment
from scipy.sparse import coo_matrix
import csv,json,time,sys
R=Path(__file__).resolve().parent
P=338; T=1440

def solve_case(inp, grouped=True, continuous=True):
    tic=time.perf_counter()
    M,nH,nL=map(int,inp.read_text().splitlines()[0].split());B=np.loadtxt(inp,dtype=int,skiprows=1);N=len(B);de=B[:,0];qty=B[:,1];fam=np.repeat([0,1],[nH,nL]);end=int(max(de)+P)
    assert end<5*1440 # all weekdays from Mon 2024-10-07
    rates=np.array([218 if t%1440<540 else 805 if 960<=t%1440<1320 else 502 for t in range(end)])
    pref=np.r_[0,np.cumsum(rates)];paths=[]
    def gen(ss,a,old,c):
        paths.append((tuple(ss),a,c))
        for f in (0,1):
            d=0 if f==old else 103 if f==1 else 40;h=a+d;e=h+P
            if not np.any(fam==f) or h>max(de[fam==f]):continue
            cc=(2000 if f else 27000)*int(pref[h]-pref[a])+9750*int(pref[e]-pref[h]);gen(ss+[(f,h)],e,f,c+cc)
    gen([],0,0,0);slots=sorted({s for path,_,_ in paths for s in path});S={s:i for i,s in enumerate(slots)};npth=len(paths)
    groups=defaultdict(list)
    for b in range(N):
        compatible=tuple(j for j,(f,h) in enumerate(slots) if f==fam[b] and h<=de[b]);groups[(int(qty[b]),compatible,0 if grouped else b)].append(b)
    groups=[((w,c),ids) for (w,c,k),ids in groups.items()];G=len(groups);offset=1+G
    ri=[];ci=[];data=[];lo=[M]+[len(ids) for _,ids in groups]+[0]*len(slots);hi=lo.copy();ub=[M]*npth;ow=[0]*npth;oc=[c/6000000 for _,_,c in paths];integ=[1]*npth
    def ent(i,j,v):ri.append(i);ci.append(j);data.append(v)
    def row(entries,l,u):
        k=len(lo);lo.append(l);hi.append(u)
        for j,v in entries:ent(k,j,v)
    for j,(path,_,_) in enumerate(paths):
        ent(0,j,1)
        for s in path:ent(offset+S[s],j,-1)
    for g,((w,comp),ids) in enumerate(groups):
        for s in comp:
            j=len(ub);ub.append(len(ids));integ.append(int(not continuous));ow.append(-w if slots[s][1]+P<=T else 0);oc.append(0);ent(1+g,j,1);ent(offset+s,j,1)
    ngassign=len(ub)-npth;z0=len(ub);L=z0+npth;big=end
    ub += [1]*npth+[end];integ += [1]*npth+[1];ow += [0]*(npth+1);oc += [0]*(npth+1)
    for j,(path,e,c) in enumerate(paths):
        z=z0+j;last=path[-2][1]+P if len(path)>=2 else 0
        row([(j,1),(z,-1)],0,np.inf);row([(j,1),(z,-M)],-np.inf,0)
        row([(L,1),(z,-big)],last-big,np.inf);row([(L,1),(z,big)],-np.inf,e+big)
    mat=coo_matrix((data,(ri,ci)),shape=(len(lo),len(ub))).tocsc();con=LinearConstraint(mat,lo,hi);bounds=Bounds(0,ub);ow=np.array(ow);oc=np.array(oc);integ=np.array(integ)
    info=dict(case=inp.stem,machines=M,batches=N,paths=npth,slots=len(slots),groups=G,original_assign_vars=sum(sum(f==fam[b] and h<=de[b] for f,h in slots) for b in range(N)),grouped_assign_vars=ngassign,integer_vars=int(integ.sum()),build_sec=time.perf_counter()-tic)
    def run(c,cs):
        st=time.perf_counter();r=milp(c,integrality=integ,bounds=bounds,constraints=cs,options={'time_limit':15,'mip_rel_gap':0,'threads':1,'random_seed':0});return r,time.perf_counter()-st
    r,t1=run(ow,[con]);info.update(status_moves=int(r.status),moves_sec=t1,moves_inc=None if r.fun is None else -r.fun,moves_bound=getattr(r,'mip_dual_bound',None))
    if r.status!=0:return info
    w=round(-r.fun);r2,t2=run(oc,[con,LinearConstraint(ow,-w,-w)]);info.update(status_cost=int(r2.status),cost_sec=t2,moves=w,cost_inc=r2.fun,cost_bound=getattr(r2,"mip_dual_bound",None))
    if r2.status!=0 and (r2.x is None or r2.fun is None):return info
    # Recover an integral optimal assignment via an independent assignment solver.
    y=np.rint(r2.x[:npth]).astype(int);actual=[];cost=0;ends=[];lasts=[]
    for j,(path,e,pc) in enumerate(paths):
        for _ in range(y[j]):
            m=len(ends);ends.append(e);lasts.append(path[-2][1]+P if len(path)>=2 else 0);a=0;old=0
            for f,h in path:
                d=0 if f==old else 103 if f==1 else 40;assert h==a+d
                # Independent per-minute tariff cost verification.
                cost+=(2000 if f else 27000)*int(rates[a:h].sum())+9750*int(rates[h:h+P].sum());actual.append((m,f,h,h+P));a=h+P;old=f
    assert len(ends)==M and len(actual)==N and max(lasts)<=min(ends)
    a=np.array(actual);allowed=(fam[:,None]==a[None,:,1])&(de[:,None]>=a[None,:,2]);score=np.where(allowed,-qty[:,None]*(a[None,:,3]<=T),np.inf);ii,jj=linear_sum_assignment(score);assert allowed[ii,jj].all();assert -score[ii,jj].sum()==w;assert abs(cost/6000000-r2.fun)<1e-5
    info.update(cost=cost/6000000,gap_moves=float(r.mip_gap),gap_cost=float(r2.mip_gap),min_slack=int(min(de[ii]-a[jj,2])),makespan=max(ends),verified=True)
    # anonymous batch index + assignment, no lot identifiers
    with open(R/(inp.stem+f'_{int(grouped)}_{int(continuous)}_assignment.csv'),'w',newline='') as f:
        out=csv.writer(f);out.writerow(['batch_index','machine','temperature','deadline','wafers','process_start','end']);out.writerows((int(i),int(a[j,0])+1,950 if fam[i]==0 else 750,int(de[i]),int(qty[i]),int(a[j,2]),int(a[j,3])) for i,j in zip(ii,jj))
    return info
if __name__=='__main__':
    args=[Path(x) for x in sys.argv[1:]] or [R/'core_input.txt',R/'scaled_42_input.txt',R/'scaled_56_input.txt']+sorted(R.glob('orders_*_input.txt'))
    rows=[]
    for inp in args:
        info=solve_case(inp);rows.append(info);print(json.dumps(info,default=lambda x:x.item()),flush=True)
    keys=list(dict.fromkeys(k for r in rows for k in r));
    with open(R/'grouped_milp_benchmark.csv','w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=keys);wr.writeheader();wr.writerows(rows)
