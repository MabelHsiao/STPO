from pathlib import Path
import pandas as pd,numpy as np
R=Path(__file__).resolve().parent; D=R/'instances'; B=pd.read_csv(R/'benchmark.csv'); C=pd.read_csv(R/'cooling.csv'); I=pd.read_csv(R/'instance_summary.csv');out=[]
def verify(inp,assignment,cool,expected_w,expected_cost,m1=False,lotcheck=False):
    M,nh,nl=map(int,inp.read_text().splitlines()[0].split()); X=np.loadtxt(inp,skiprows=1,dtype=int); fam=np.repeat([950,750],[nh,nl]); S=pd.read_csv(assignment)
    if m1:
        S=S.rename(columns={'batch':'batch_index','start':'process_start'});S['temperature']=np.where(S.family==0,950,750);S['machine']+=1
    S=S.sort_values('batch_index');assert S.batch_index.tolist()==list(range(len(X)));assert np.array_equal(S.deadline,X[:,0]) and np.array_equal(S.wafers,X[:,1]) and np.array_equal(S.temperature,fam);assert S.machine.between(1,M).all();assert (S.process_start<=S.deadline).all();assert (S.end-S.process_start==338).all()
    ends=[];last=[];cost=0
    def rates(a,b):return sum(218 if t%1440<540 else 805 if 960<=t%1440<1320 else 502 for t in range(a,b))
    for m in range(1,M+1):
        a=0;old=950;l=0
        for x in S[S.machine==m].sort_values('process_start').itertuples():
            d=0 if old==x.temperature else (cool if x.temperature==750 else 40);assert x.process_start==a+d;l=a;cost+=(2000 if x.temperature==750 else 27000)*rates(a,x.process_start)+9750*rates(x.process_start,x.end);old=x.temperature;a=x.end
        ends.append(a);last.append(l)
    assert max(last)<=min(ends);w=int(S.loc[S.end<=1440,'wafers'].sum());cost/=6000000;assert w==expected_w and abs(cost-expected_cost)<1e-5
    nlot=0
    if lotcheck:
        L=pd.read_csv(D/(inp.stem+'_lots.csv')).set_index('lot');F=pd.read_csv(D/(inp.stem+'_foups.csv')).set_index('foup'); A=pd.read_csv(D/(inp.stem+'_batches.csv'));seen=[];used=[]
        for j,x in A.iterrows():
            ids=list(map(int,x.foups.split(';')));assert len(ids)<=6;f=F.loc[ids];used+=ids;assert f.wafers.sum()==x.wafers<=150 and f.deadline.min()==x.deadline and (f.family==x.family).all();assert x.wafers==X[j,1] and x.deadline==X[j,0] and x.family==fam[j]
            for y in f.itertuples():
                z=L.loc[y.lots.split(';')];seen+=z.index.tolist();assert z.available.all() and (z.arrival<=0).all() and (z.family==y.family).all();assert z.wafers.sum()==y.wafers<=25 and z.deadline.min()==y.deadline;assert (z.deadline==z.arrival+np.where(z.family==950,2880,1440)).all();assert (z.deadline>=S.iloc[j].process_start).all()
        assert sorted(seen)==sorted(L[L.available].index) and sorted(used)==sorted(F.index);nlot=len(seen)
    out.append(dict(case=inp.stem,assignment=assignment.name,cooling_min=cool,moves=w,cost=cost,lot_count=nlot,min_slack=int((S.deadline-S.process_start).min()),verified=True))
for x in I.itertuples():
    for m,s in [('M1',None),('M2','0_0'),('M3','1_0'),('M4','0_1'),('M5','1_1')]:
        r=B[(B.instance==x.case)&(B.method==m)];assert len(r)==3 and (r.status_moves==0).all() and (r.status_cost==0).all() and r.moves.nunique()==1 and r.cost.max()-r.cost.min()<1e-5
        a=D/(x.case+'_M1_stage2.csv') if s is None else R/(x.case+'_'+s+'_assignment.csv');verify(D/(x.case+'.txt'),a,103,r.moves.iloc[0],r.cost.iloc[0],m=='M1',True)
for r in C.itertuples():
    assert r.status_moves==r.status_cost==0;verify(D/(r.case+'.txt'),D/(r.case+'_h5_b0_assignment.csv'),r.cool,r.moves,r.cost)
pd.DataFrame(out).to_csv(R/'saved_schedule_audit.csv',index=False);print('Verified saved schedules:',len(out),'lot-level:',sum(x['lot_count']>0 for x in out))
