"""Independent verification of all saved schedules using frozen inputs, no model/solver imports."""
import csv
from pathlib import Path
R=Path(__file__).resolve().parent
out=[]
for file in ('results.csv','ablation.csv'):
 for r in csv.DictReader((R/file).open()):
  case=r['case'];path=R/'schedules'/f"{case}_{r['model']}_{r['solver']}_{r['stage']}.csv"
  lines=(R/'inputs'/f'{case}.txt').read_text().splitlines();M,nh,nl=map(int,lines[0].split());data=[tuple(map(int,line.split())) for line in lines[1:]];seq=[[] for _ in range(M)];seen=set();W=C=E=0
  for row in csv.DictReader(path.open()):
   i,m,g,h,e=(int(row[k]) for k in ('batch','machine','family','trackin','completion'));d,w=data[i];assert 0<=i<len(data) and i not in seen and 1<=m<=M and g==int(i>=nh) and h<=d and e==h+338 and int(row['deadline'])==d and int(row['wafers'])==w;seen.add(i);seq[m-1].append((h,e,g));W+=w*(e<=1440)
  assert len(seen)==len(data)==nh+nl
  starts=[];ends=[]
  def tariff(t):
   t%=1440;return 218 if t<540 else 805 if 960<=t<1320 else 502
  for jobs in seq:
   t=0;old=0;last=0
   for h,e,g in sorted(jobs):
    last=t;delta=0 if g==old else 103 if g==1 else 40;assert h==t+delta;power=2000 if g else 27000;E+=power*delta+9750*338;C+=power*sum(tariff(k) for k in range(t,h))+9750*sum(tariff(k) for k in range(h,e));t=e;old=g
   starts.append(last);ends.append(t)
  assert max(starts)<=min(ends);assert (W,C,E)==tuple(int(float(r[k])) for k in ('W','C_num','E_num'));out.append(dict(case=case,model=r['model'],solver=r['solver'],stage=r['stage'],W=W,C_num=C,E_num=E,verified=True))
with (R/'independent_audit.csv').open('w',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(out[0]));wr.writeheader();wr.writerows(out)
print('Independently verified',len(out),'schedules')
