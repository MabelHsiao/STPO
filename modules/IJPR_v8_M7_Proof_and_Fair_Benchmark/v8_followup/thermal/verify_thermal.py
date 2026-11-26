from pathlib import Path
import csv
R=Path(__file__).resolve().parent
out=[]
def rate(t):
 t%=1440;return 218 if t<540 else 805 if 960<=t<1320 else 502
def audit(path,seed,P,initial_high=None):
 lines=(R/(f'large_224_{seed}_het.txt' if initial_high is None else 'I1.txt')).read_text().splitlines();M,nh,nl=map(int,lines[0].split());data=[tuple(map(int,line.split())) for line in lines[1:]];seq=[[] for _ in range(M)];seen=set();W=C=E=0
 for row in csv.DictReader(path.open()):
  i,m,g,h,e=(int(row[k]) for k in ('batch','machine','family','trackin','completion'));assert 0<=i<len(data) and i not in seen and 1<=m<=M;d,w=data[i];assert g==int(i>=nh) and h<=d and e==h+P and int(row['deadline'])==d and int(row['wafers'])==w;seen.add(i);seq[m-1].append((h,e,g));W+=w*(e<=1440)
 assert len(seen)==len(data)==nh+nl;starts=[];ends=[]
 for m,jobs in enumerate(seq):
  t=0;old=0 if initial_high is None or m<initial_high else 1;last=0
  for h,e,g in sorted(jobs):
   last=t;delta=0 if g==old else 103 if g==1 else 40;assert h==t+delta;power=2000 if g else 27000;E+=power*delta+9750*P;C+=power*sum(rate(k) for k in range(t,h))+9750*sum(rate(k) for k in range(h,e));t=e;old=g
  starts.append(last);ends.append(t)
 assert max(starts)<=min(ends);return W,C,E
for r in csv.DictReader((R/'results.csv').open()):
 path=R/'schedules'/f"{r['case']}_{r['model']}_{r['solver']}.csv";W,C,E=audit(path,int(r['seed']),int(r['P']));assert (W,C,E)==tuple(int(r[k]) for k in ('W','C_num','E_num'));out.append(dict(schedule=path.name,W=W,C_num=C,E_num=E,verified=True,agrees_solver=True))
for path in sorted((R/'schedules').glob('recheck_*.csv')):
 W,C,E=audit(path,2,300);out.append(dict(schedule=path.name,W=W,C_num=C,E_num=E,verified=True,agrees_solver=(W==19480 and C==297474513500)))
if (R/'mixed.csv').exists():
 for r in csv.DictReader((R/'mixed.csv').open()):
  path=R/'schedules'/f"mixed_H{r['H']}_{r['model']}.csv";W,C,E=audit(path,None,338,int(r['H']));assert (W,C,E)==tuple(int(r[k]) for k in ('W','C_num','E_num'));out.append(dict(schedule=path.name,W=W,C_num=C,E_num=E,verified=True,agrees_solver=True))
with (R/'independent_audit.csv').open('w',newline='') as f:
 wr=csv.DictWriter(f,fieldnames=list(out[0]));wr.writeheader();wr.writerows(out)
print('Verified',len(out),'schedules')
