"""Independent saved-schedule audit. No solver or model-builder imports."""
from pathlib import Path
from fractions import Fraction
import csv, json
R=Path(__file__).resolve().parent

def verify(case,high,path):
    lines=(R/'inputs'/f'{case}.txt').read_text().splitlines(); M,nh,nl=map(int,lines[0].split()); data=[tuple(map(int,x.split())) for x in lines[1:]]
    rows=list(csv.DictReader(path.open())); seen=set(); machine=[[] for _ in range(M)]; total=0; energy=0; moves=0; slack=10**9
    for row in rows:
        if 'batch' in row:
            i=int(row['batch']); f=int(row['family']); h=int(row['trackin']); e=int(row['completion'])
        else:
            i=int(row['batch_index']); f={950:0,750:1}[int(row['temperature'])]; h=int(row['process_start']); e=int(row['end'])
        m=int(row['machine'])-1; d,w=data[i]; assert i not in seen and 0<=m<M and f==int(i>=nh) and int(row['deadline'])==d and int(row['wafers'])==w
        assert h<=d and e-h==338; seen.add(i); machine[m].append((h,e,f)); moves+=w*(e<=1440); slack=min(slack,d-h)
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
records=[]
for solver in ('highs','cbc'):
    for suite in ('core','M3_target','anomaly'):
        for r in csv.DictReader((R/f'{solver}_{suite}_summary.csv').open()):
            if r['verified']!='True':continue
            path=R/'schedules'/f"{solver}_{suite}_{r['case']}_{r['method']}_{int(r['presolve']=='True')}_{r['cost_scale']}.csv"
            w,c,e,slack,end=verify(r['case'],int(r['initial_high']),path)
            assert w==int(float(r['moves'])) and abs(float(c)-float(r['cost']))<1e-5
            records.append(dict(solver=solver,suite=suite,case=r['case'],method=r['method'],presolve=r['presolve'],cost_scale=r['cost_scale'],moves=w,cost_numerator=c.numerator,cost_denominator=c.denominator,cost_NTD=float(c),energy_kWh=float(e),min_slack=slack,makespan=end,verified=True,matches_reference=r['matches_reference']))
with (R/'independent_schedule_audit.csv').open('w',newline='') as f:
    out=csv.DictWriter(f,fieldnames=list(records[0]));out.writeheader();out.writerows(records)
print('verified',len(records),'saved schedules; core',sum(r['suite']=='core' for r in records),'matching reference',sum(r['matches_reference']=='True' for r in records))
