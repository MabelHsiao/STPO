"""Independent schedule checker; uses CSV files and frozen inputs, no MILP imports."""
from pathlib import Path
from fractions import Fraction
import csv
R=Path(__file__).resolve().parent

def verify(inp,p,P=338):
 lines=inp.read_text().splitlines();M,nh,nl=map(int,lines[0].split());data=[tuple(map(int,x.split())) for x in lines[1:]];rows=list(csv.DictReader(p.open()));seen=set();machines=[[] for _ in range(M)];moves=cost=energy=0;slack=10**9
 for r in rows:
  if 'batch_index' in r:i=int(r['batch_index']);f={950:0,750:1}[int(r['temperature'])];h=int(r['process_start']);e=int(r['end']);m=int(r['machine'])-1
  elif 'trackin' in r:i=int(r['batch']);f=int(r['family']);h=int(r['trackin']);e=int(r['completion']);m=int(r['machine'])-1
  else:i=int(r['batch']);f=int(r['family']);h=int(r['start']);e=int(r['end']);m=int(r['machine'])
  assert 0<=i<len(data) and 0<=m<M and i not in seen;d,w=data[i];assert f==int(i>=nh) and int(r['deadline'])==d and int(r['wafers'])==w;assert e-h==P and h<=d;seen.add(i);machines[m].append((h,e,f));moves+=w*(e<=1440);slack=min(slack,d-h)
 assert seen==set(range(nh+nl));ends=[];last=[]
 def rate(t):u=t%1440;return 218 if u<540 else 805 if 960<=u<1320 else 502
 for seq in machines:
  t=0;old=0;before=0
  for h,e,f in sorted(seq):
   before=t;d=0 if old==f else 103 if f else 40;assert h==t+d;power=2000 if f else 27000;cost+=sum(power*rate(k) for k in range(t,h))+sum(9750*rate(k) for k in range(h,e));energy+=power*d+9750*P;t=e;old=f
  ends.append(t);last.append(before)
 assert max(last)<=min(ends);return moves,Fraction(cost,6000000),Fraction(energy,60000),slack,max(ends)

def run():
 records=[]
 def add(suite,case,model,stage,inp,p,w,c,P=338):
  a,b,e,s,z=verify(inp,p,P);assert a==int(float(w)) and abs(float(b)-float(c))<1e-5,(suite,case,model,stage,a,b,w,c);records.append(dict(suite=suite,case=case,model=model,stage=stage,process_min=P,moves=a,cost_NTD=float(b),cost_numerator=b.numerator,cost_denominator=b.denominator,energy_kWh=float(e),min_slack=s,makespan=z,verified=True,schedule=str(p.relative_to(R))))
 for folder in sorted(R.glob('highs_*')):
  if not folder.is_dir():continue
  for p in sorted(folder.glob('I?_summary.csv')):
   r=next(csv.DictReader(p.open()));case=r['case'];inp=folder/'inputs'/f'{case}.txt'
   for stage in ('stage1','stage2'):
    if r.get(stage+'_verified')=='True':add(folder.name,case,'M1',stage,inp,folder/'inputs'/f'{case}_M1_{stage}.csv',r[stage+'_verified_moves'],r[stage+'_verified_cost'])
 for suite in ('scale','thermal'):
  for p in sorted((R/suite).glob('*_summary.csv')):
   for r in csv.DictReader(p.open()):
    if r.get('verified')!='True':continue
    case=r['case'];model=r['model'];inp=R/suite/f'{case}.txt';M=int(inp.read_text().split()[0]);P=int(r.get('process_min',338));sch=R/'schedules'/f'{case}_H{M}_M6.csv' if model=='M6' else R/f'{case}_{int(model=="M5")}_{int(model=="M5")}_assignment.csv';add(suite,case,model,'stage2',inp,sch,r['moves'],r['cost'],P)
 for p in sorted((R/'equal_time').glob('*_summary.csv')):
  for r in csv.DictReader(p.open()):
   if r.get('verified')!='True' or r['method']=='NSGA-II':continue
   case=r['case'];model=r['method'];inp=R/'equal_time'/f'{case}.txt';M=int(inp.read_text().split()[0]);sch=R/'schedules'/f'{case}_H{M}_M6.csv' if model=='M6' else R/f'{case}_0_0_assignment.csv';add('equal_time',case,model,'stage2',inp,sch,r['moves'],r['cost'])
 with (R/'independent_audit.csv').open('w',newline='') as f:
  writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
 print('verified',len(records),'schedules')
if __name__=='__main__':run()
