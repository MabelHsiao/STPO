"""Independent checks of generalised throughput bounds and closed-form theorem.
Uses only Python standard library; copied anonymous archive inputs in archive_inputs/.
"""
import random, math, csv, json
from pathlib import Path
from functools import lru_cache
R=Path(__file__).resolve().parent
rng=random.Random(20261125)

def capacity(t,offset,p): return max(0,1+(t-offset)//p)
def bound(jobs,initial,p,T,dc,dh):
    # jobs: (family 0=H/1=L, deadline, weight)
    q=T//p; r=T-q*p; M=len(initial); losses=0; ks=[]
    if any(d<0 for f,d,w in jobs): return None
    for f,dur in [(1,dc),(0,dh)]:
        own=initial.count(f); other=M-own; k=0
        ds=sorted(d for g,d,w in jobs if g==f)
        for t in sorted(set(ds)):
            demand=sum(d<=t for d in ds)
            u=capacity(t,dur,p); v=capacity(t,0,p)
            rem=max(0,demand-own*v)
            if rem>other*u: return None
            if t<q*p+dur and rem:
                k=max(k,(rem+u-1)//u)
        ks.append(k)
        if dur>r: losses+=k
    B=min(len(jobs),M*q-losses)
    ws=sorted((w for f,d,w in jobs),reverse=True)
    return dict(K_c=ks[0],K_h=ks[1],B=B,old=min(sum(ws),B*max(ws,default=0)),tight=sum(ws[:B]))

def exact(jobs,initial,p,T,dc,dh):
    # Enumerate all earliest-available furnace choices, including ties, and all remaining batches.
    # Canonicalise identical machines and identical jobs; no analytic bound used.
    @lru_cache(None)
    def go(states,remaining):
        if not remaining:return 0
        t=states[0][0]; ans=-1
        for j,(s,old) in enumerate(states):
            if s!=t:break
            if j and states[j]==states[j-1]:continue
            for i,(f,D,w) in enumerate(remaining):
                if i and remaining[i]==remaining[i-1]:continue
                h=t+(0 if f==old else dc if f else dh)
                if h>D:continue
                end=h+p
                ns=tuple(sorted(states[:j]+((end,f),)+states[j+1:]))
                tail=go(ns,remaining[:i]+remaining[i+1:])
                if tail>=0:ans=max(ans,tail+(w if end<=T else 0))
        return ans
    return go(tuple(sorted((0,f) for f in initial)),tuple(sorted(jobs)))

def timing(path,p,dc,dh):
    t=0; f0=0; last=0; slots=[]
    for f in path:
        last=t; h=t+(0 if f==f0 else dc if f else dh); t=h+p; slots.append((f,h,t));f0=f
    return last,t,slots

def construct(M,p,q,r,dc,dh,DL,nH,nL):
    c=dc+dh; T=q*p+r; a=1+(DL-dc)//p; K=(nL+a-1)//a; V=(nH+nL)*p+K*c; DH=(V+M-1)//M+dh
    assert 0<=r<p and c<=p and dc<=DL<(q-1)*p and 1<=a<=q-1 and nL<=M*a and nH>=M*q
    paths=[]; left=nL
    for m in range(M):
        l=min(a,left);left-=l; length=q-(l>0 and c>r)
        paths.append([1]*l+[0]*(length-l))
    prefix=[timing(path,p,dc,dh) for path in paths]
    assert max(x[0] for x in prefix)<=min(x[1] for x in prefix)
    hleft=nH-sum(path.count(0) for path in paths)
    assert hleft>=0
    av=[x[1] for x in prefix]
    for _ in range(hleft):
        j=min(range(M),key=lambda i:av[i]);paths[j].append(0);av[j]=timing(paths[j],p,dc,dh)[1]
    vals=[timing(path,p,dc,dh) for path in paths];slots=[s for v in vals for s in v[2]]
    assert max(v[0] for v in vals)<=min(v[1] for v in vals)
    assert len(slots)==nH+nL and sum(f for f,h,e in slots)==nL
    assert all(h<=(DL if f else DH) for f,h,e in slots)
    predicted=M*q-(K if c>r else 0)
    assert sum(e<=T for f,h,e in slots)==predicted
    return predicted,DH,K

def archived():
    rows=[]
    for row in csv.DictReader((R/'archive_inputs'/'cases.csv').open()):
        M,nh,nl=map(int,(R/'archive_inputs'/row['file']).read_text().splitlines()[0].split())
        data=[tuple(map(int,line.split())) for line in (R/'archive_inputs'/row['file']).read_text().splitlines()[1:]]
        jobs=[(i>=nh,d,w) for i,(d,w) in enumerate(data)]; mh=int(row['initial_high']);b=bound(jobs,[0]*mh+[1]*(M-mh),338,1440,103,40)
        W=int(float(row['moves']));assert b and W<=b['tight']<=b['old'];rows.append({**row,**b,'old_gap':b['old']-W,'tight_gap':b['tight']-W})
    with (R/'archived_bounds.csv').open('w',newline='') as f:
        out=csv.DictWriter(f,fieldnames=rows[0].keys());out.writeheader();out.writerows(rows)
    return rows

def main():
    rows=archived();print('Archived bounds:',len(rows),flush=True)
    # Original numerical theorem parameter grid, with the new sufficient deadline checked against 2880.
    for dc in range(121):
        for nL in range(16):
            v,DH,k=construct(5,338,4,88,dc,40,800,20,nL)
            assert DH<=2880 and v==20-((nL+2)//3 if dc>48 else 0)
    modes={'no_loss':0,'loss':0,'zero_low':0,'threshold_equality':0,'c_equals_p':0,'max_low':0}
    for _ in range(10000):
        M=rng.randint(1,10);p=rng.randint(2,500);q=rng.randint(2,9);r=rng.randrange(p)
        dc=rng.randrange(min(p,(q-1)*p-1)+1);dh=rng.randrange(p-dc+1);DL=rng.randint(dc,(q-1)*p-1);a=1+(DL-dc)//p
        nL=rng.randint(0,M*a);nH=M*q+rng.randint(0,M*q)
        v,DH,K=construct(M,p,q,r,dc,dh,DL,nH,nL)
        modes['no_loss' if dc+dh<=r else 'loss']+=1
        modes['zero_low']+=nL==0;modes['threshold_equality']+=dc+dh==r;modes['c_equals_p']+=dc+dh==p;modes['max_low']+=nL==M*a
    # Independent enumeration for small generalised theorem instances.
    small=0; loss=0; equality=0
    for _ in range(300):
        M=rng.randint(1,3);p=rng.randint(2,8);q=rng.randint(2,3);r=rng.randrange(p);dc=rng.randrange(min(p,(q-1)*p-1)+1);dh=rng.randrange(p-dc+1);DL=rng.randint(dc,(q-1)*p-1);a=1+(DL-dc)//p;nL=rng.randint(0,min(M*a,12-M*q));nH=M*q
        pred,DH,K=construct(M,p,q,r,dc,dh,DL,nH,nL)
        jobs=[(0,DH,1)]*nH+[(1,DL,1)]*nL
        assert exact(jobs,[0]*M,p,q*p+r,dc,dh)==pred
        small+=1;loss+=dc+dh>r and nL>0;equality+=dc+dh==r
    # Random heterogeneous and mixed initial-state instances, including cases with both transition durations > r.
    feasible=0;infeasible=0;bound_proves_infeas=0;tighter=0;both=0;max_tightening=0
    for _ in range(1500):
        M=rng.randint(1,3);p=rng.randint(2,6);T=rng.randint(p,4*p);dc=rng.randint(0,2*p);dh=rng.randint(0,2*p);initial=[rng.randrange(2) for _ in range(M)]
        jobs=[(rng.randrange(2),rng.randint(0,5*p),rng.randint(1,150)) for i in range(rng.randint(1,8))]
        b=bound(jobs,initial,p,T,dc,dh);opt=exact(jobs,initial,p,T,dc,dh)
        if b is None:assert opt==-1;bound_proves_infeas+=1
        if opt==-1:infeasible+=1;continue
        feasible+=1;assert b is not None and opt<=b['tight']<=b['old']
        tighter+=b['tight']<b['old'];max_tightening=max(max_tightening,b['old']-b['tight']);both+=dc>T%p and dh>T%p and 0 in initial and 1 in initial
    result={'archive_cases':len(rows),'archive_tighter':sum(r['tight']<r['old'] for r in rows),'original_grid_constructive':1936,'general_constructive':10000,'general_constructive_modes':modes,'independent_closed_form_exact':small,'exact_loss_cases':loss,'exact_threshold_equality':equality,'random_bound_cases':1500,'random_feasible':feasible,'random_infeasible':infeasible,'infeasible_certified_by_bound':bound_proves_infeas,'random_feasible_tighter':tighter,'random_feasible_both_transitions_exceed_residual_mixed':both,'max_random_bound_tightening':max_tightening}
    (R/'summary.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':main()
