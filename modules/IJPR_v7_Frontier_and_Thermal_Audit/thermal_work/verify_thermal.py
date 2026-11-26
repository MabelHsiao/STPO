"""Independent saved-schedule audit. No solver or model-builder imports."""
from pathlib import Path
from fractions import Fraction
import csv, json
R=Path(__file__).resolve().parent

def verify(case,high,path,P):
    lines=(R/'thermal'/f'{case}.txt').read_text().splitlines(); M,nh,nl=map(int,lines[0].split()); data=[tuple(map(int,x.split())) for x in lines[1:]]
    rows=list(csv.DictReader(path.open())); seen=set(); machine=[[] for _ in range(M)]; total=0; energy=0; moves=0; slack=10**9
    for row in rows:
        if 'batch' in row:
            i=int(row['batch']); f=int(row['family']); h=int(row['trackin']); e=int(row['completion'])
        else:
            i=int(row['batch_index']); f={950:0,750:1}[int(row['temperature'])]; h=int(row['process_start']); e=int(row['end'])
        m=int(row['machine'])-1; d,w=data[i]; assert i not in seen and 0<=m<M and f==int(i>=nh) and int(row['deadline'])==d and int(row['wafers'])==w
        assert h<=d and e-h==P; seen.add(i); machine[m].append((h,e,f)); moves+=w*(e<=1440); slack=min(slack,d-h)
    assert seen==set(range(nh+nl))
    last=[]; ends=[]
    def tariff(t):
        k=t%1440
        return 218 if k<540 else 805 if 960<=k<1320 else 502
    for m,seq in enumerate(machine):
        t=0; old=int(m>=high); before=0
        for h,e,f in sorted(seq):
            before=t; trans=0 if f==old else 103 if f==1 else 40
            assert h==t+trans
            power=2000 if f==1 else 27000
            total+=sum(power*tariff(k) for k in range(t,h))+sum(9750*tariff(k) for k in range(h,e))
            energy+=power*(h-t)+9750*(e-h); old=f;t=e
        last.append(before);ends.append(t)
    assert max(last)<=min(ends)
    return moves,Fraction(total,6000000),Fraction(energy,60000),slack,max(ends)


import pandas as pd
records=[]
for source in sorted((R/'thermal').glob('*_summary.csv')):
 for r in csv.DictReader(source.open()):
  if r['verified']!='True':continue
  case=r['case'];model=r['model'];P=int(r['process_min']);replacement=case=='thermal_300_3' and model=='M5'
  path=R/'schedules'/f'{case}_H40_M6.csv' if model=='M6' else R/f"{case}_{'0_0' if model=='M2' else '1_1'}_assignment.csv"
  w,c,e,slack,end=verify(case,40,path,P)
  target=49531.61645833333 if replacement else float(r['cost'])
  assert w==int(float(r['moves'])) and abs(float(c)-target)<1e-5
  records.append(dict(case=case,model=model,solver='cbc' if replacement else 'highs',moves=w,cost_NTD=float(c),min_slack=slack,makespan=end,verified=True))
pd.DataFrame(records).to_csv(R/'thermal_independent_audit.csv',index=False)
print('independently verified',len(records))
