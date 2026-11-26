from pathlib import Path
import numpy as np, pandas as pd, time, traceback
from concurrent.futures import ProcessPoolExecutor,as_completed
from thermal_path import solve_case
R=Path(__file__).resolve().parent
Q={950:2880,750:1440};T=1440;P=338
AGE=pd.read_csv(R/'reference_ages.csv');POOLS={f:np.sort(AGE.loc[AGE.temperature==f,'age'].to_numpy(int)) for f in Q}
def generate(n,ratio,pi,shift,seed,mode):
    rng=np.random.default_rng(seed);u=rng.random((n,3));lag=np.rint(rng.triangular(180,240,360,n)).astype(int)
    low=int(round(n*ratio));fam=np.array([750]*low+[950]*(n-low));split=np.zeros(n,bool)
    for f in Q:
        ix=np.flatnonzero(fam==f);split[ix[np.argsort(u[ix,1])[:round(len(ix)*pi)]]]=True
    rows=[]
    for i,f in enumerate(fam):
        pool=POOLS[f];age=max(0,int(pool[min(int(u[i,0]*len(pool)),len(pool)-1)])+shift+int(round((u[i,2]-.5)*10)))
        if split[i]:
            rm=-age if mode=='closed' else -age+int(lag[i]);rp=rm-int(lag[i]);parts=[('pilot',2,rp),('mother',23,rm)]
        else: parts=[('standard',25,-age)]
        for typ,w,arr in parts:
            rows.append(dict(parent=i+1,lot=f'{i+1}_{typ}',family=int(f),kind=typ,wafers=w,arrival=int(arr),deadline=int(arr+Q[f]),available=arr<=0,pi_run=bool(split[i]),lag=int(lag[i]) if split[i] else None))
    return pd.DataFrame(rows)
def batch(lots,cross=True):
    ready=lots[lots.available];fo=[];ba=[]
    for f,df in ready.groupby('family',sort=False):
        d={r.lot:r for r in df.itertuples()};used=set();bins=[]
        for _,x in df.groupby('parent',sort=True):
            if len(x)==2 and x.wafers.sum()==25:
                ids=x.lot.tolist();bins.append(ids);used.update(ids)
        rest=sorted([r for r in d.values() if r.lot not in used],key=lambda r:(-r.wafers,r.deadline,r.lot));free=[]
        for r in rest:
            for k,(ids,rem) in enumerate(free):
                if cross and r.wafers<=rem:
                    ids.append(r.lot);free[k]=(ids,rem-r.wafers);break
            else:free.append(([r.lot],25-r.wafers))
        bins.extend(ids for ids,_ in free);fs=[]
        for ids in bins:
            rs=[d[i] for i in ids];w=sum(r.wafers for r in rs);deadline=min(r.deadline for r in rs);assert w<=25 and all(r.family==f and r.available for r in rs)
            fid=len(fo)+1;fo.append(dict(foup=fid,family=f,wafers=w,deadline=deadline,lots=';'.join(ids)));fs.append(fo[-1])
        fs.sort(key=lambda r:(r['deadline'],-r['wafers'],r['foup']))
        for j in range(0,len(fs),6):
            group=fs[j:j+6];ba.append(dict(batch=len(ba)+1,family=f,wafers=sum(r['wafers'] for r in group),deadline=min(r['deadline'] for r in group),foups=';'.join(str(r['foup']) for r in group)))
    f=pd.DataFrame(fo);b=pd.DataFrame(ba).sort_values(['family','deadline'],ascending=[False,True]).reset_index(drop=True)
    assert b.wafers.sum()==f.wafers.sum()==ready.wafers.sum();assert b.wafers.max()<=150;assert f.wafers.max()<=25;assert len(set(';'.join(f.lots).split(';')))==len(ready);assert max(len(x.split(';')) for x in b.foups)<=6
    return f,b
def edd(b,M,MH):
    a=np.zeros(M,dtype=int);state=np.array([950]*MH+[750]*(M-MH));cost=0;w=0;late=0;maxlate=0
    rate=lambda t:218 if t%1440<540 else 805 if 960<=t%1440<1320 else 502
    for r in b.sort_values(['deadline','batch']).itertuples():
        m=int(a.argmin());start=int(a[m]);d=0 if state[m]==r.family else 103 if r.family==750 else 40;h=start+d;e=h+P
        cost+=(2000 if r.family==750 else 27000)*sum(map(rate,range(start,h)))+9750*sum(map(rate,range(h,e)));a[m]=e;state[m]=r.family;late+=h>r.deadline;maxlate=max(maxlate,h-r.deadline);w+=r.wafers if e<=T else 0
    return dict(edd_moves=w,edd_cost=cost/6000000,edd_late_batches=late,edd_max_lateness=maxlate)
def run(spec):
    name,n,M,MH,ratio,pi,shift,seed,mode=spec;case=f'{name}_s{seed:02d}';D=R/'instances';D.mkdir(exist_ok=True)
    start=time.perf_counter();lots=generate(n,ratio,pi,shift,seed,mode);f,b=batch(lots,cross=not name.startswith("parentonly_"));ready=lots[lots.available];nh=int((b.family==950).sum());nl=len(b)-nh
    inp=D/(case+'.txt');np.savetxt(inp,b[['deadline','wafers']].to_numpy(int),fmt='%d',header=f'{M} {nh} {nl}',comments='')
    lots.to_csv(D/(case+'_lots.csv'),index=False);f.to_csv(D/(case+'_foups.csv'),index=False);b.to_csv(D/(case+'_batches.csv'),index=False)
    info=dict(case=case,design=name,seed=seed,mode=mode,parents=n,machines=M,initial_high=MH,low_ratio=ratio,pi_ratio=pi,age_shift=shift,ready_lots=len(ready),wafers=int(ready.wafers.sum()),pending_wafers=int(lots[~lots.available].wafers.sum()),small_lots=int((ready.wafers==2).sum()),foups=len(f),batches=len(b),low_batches=nl,lag_mean=float(lots[lots.kind=='pilot'].lag.mean()),min_deadline=int(b.deadline.min()),**edd(b,M,MH))
    try:
        res=solve_case(inp,MH);info.update({k:v for k,v in res.items() if k!='case'});info['elapsed_sec']=time.perf_counter()-start
    except Exception as e:info['error']=repr(e);info['traceback']=traceback.format_exc()
    return info
def designs():
    specs={}
    def add(name,n=168,M=5,MH=5,ratio=.5,pi=.2,shift=0,mode='closed'):
        specs[name]=(name,n,M,MH,ratio,pi,shift,mode)
    for k in [1,2,4,8]:add(f'scale_{k}x',n=168*k,M=5*k,MH=5*k)
    for n in [96,120,144,192]:add(f'workload_{n}',n=n)
    for r in [.25,.5,.75]:
        for h in [0,2,5]:
            if r==.5 and h==5:continue
            add(f'mix_{int(r*100)}_H{h}',ratio=r,MH=h)
    for s in [-120,120]:add(f'age_shift_{s}',shift=s)
    for p in [0,.4]:add(f'pirun_{int(p*100)}',pi=p)
    for p in [0,.2,.4]:add(f'open_pirun_{int(p*100)}',pi=p,mode='open')
    return [(*a[:-1],seed,a[-1]) for a in specs.values() for seed in range(1,11)]
if __name__=='__main__':
    jobs=designs();out=[]
    with ProcessPoolExecutor(max_workers=4) as ex:
        futures=[ex.submit(run,x) for x in jobs]
        for f in as_completed(futures):
            r=f.result();out.append(r);print(r['case'],r.get('status_moves'),r.get('status_cost'),r.get('moves'),r.get('error',''),flush=True)
            pd.DataFrame(out).sort_values(['design','seed']).to_csv(R/'results.csv',index=False)
