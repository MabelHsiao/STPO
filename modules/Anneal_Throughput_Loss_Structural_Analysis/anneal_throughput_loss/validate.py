"""Independent reconstruction checks for all saved schedules."""
from pathlib import Path
import numpy as np,pandas as pd
R=Path(__file__).resolve().parent
out=[]
for r in pd.read_csv(R/'results.csv').itertuples():
    inp=R/'instances'/(r.case+'.txt'); M,nH,nL=map(int,inp.read_text().splitlines()[0].split()); b=np.loadtxt(inp,dtype=int,skiprows=1)
    x=pd.read_csv(inp.with_name(inp.stem+'_h5_b0_assignment.csv')).sort_values('batch_index'); assert list(x.batch_index)==list(range(len(b)))
    assert np.array_equal(x.deadline.to_numpy(),b[:,0]);assert np.array_equal(x.wafers.to_numpy(),b[:,1]);assert np.array_equal(x.temperature.to_numpy(),[950]*nH+[750]*nL)
    assert (x.process_start<=x.deadline).all();assert (x.end-x.process_start==338).all();assert (x.wafers<=150).all()
    cooling=0 if r.mode=='no_cooling_delay' else 103
    cost=0;last=[];ends=[]
    def rate(t):return 218 if t%1440<540 else 805 if 960<=t%1440<1320 else 502
    for m in range(1,M+1):
        a=0;f=950;last_start=0
        for j in x[x.machine==m].sort_values('process_start').itertuples():
            d=0 if j.temperature==f else cooling if j.temperature==750 else 40
            assert j.process_start==a+d
            last_start=a;cost+=sum(rate(t) for t in range(a,j.process_start))*(2000 if j.temperature==750 else 27000)
            cost+=sum(rate(t) for t in range(j.process_start,j.end))*9750
            a=j.end;f=j.temperature
        last.append(last_start);ends.append(a)
    assert max(last)<=min(ends);assert x.loc[x.end<=1440,'wafers'].sum()==r.moves;assert abs(cost/6000000-r.cost)<1e-6
    assert r.moves<=min(r.wafers,150*r.bound_batches)
    out.append({'case':r.case,'moves':r.moves,'cost':r.cost,'minimum_slack':int((x.deadline-x.process_start).min()),'verified':True})
pd.DataFrame(out).to_csv(R/'independent_validation.csv',index=False)
print('Validated',len(out),'schedules')
