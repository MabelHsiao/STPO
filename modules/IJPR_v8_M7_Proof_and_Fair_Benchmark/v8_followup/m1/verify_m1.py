from pathlib import Path
import csv
r=Path(__file__).resolve().parent
lines=(r/'I7.txt').read_text().splitlines();M,nh,nl=map(int,lines[0].split());data=[tuple(map(int,line.split())) for line in lines[1:]];seq=[[] for _ in range(M)];seen=set();W=C=0
for row in csv.DictReader((r/'cbc/I7_M1_stage2.csv').open()):
 i,m,g,h,e=[int(row[k]) for k in ('batch','machine','family','start','end')];assert 0<=i<len(data) and i not in seen and 0<=m<M;d,w=data[i];assert h<=d and e==h+338 and g==int(i>=nh) and int(row['wafers'])==w and int(row['deadline'])==d;seen.add(i);seq[m].append((h,e,g));W+=w*(e<=1440)
assert len(seen)==len(data);ends=[];starts=[]
def rate(t):
 t%=1440;return 218 if t<540 else 805 if 960<=t<1320 else 502
for jobs in seq:
 t=0;old=0;last=0
 for h,e,g in sorted(jobs):
  last=t;dt=0 if g==old else 103 if g else 40;assert h==t+dt;C+=(2000 if g else 27000)*sum(rate(x) for x in range(t,h))+9750*sum(rate(x) for x in range(h,e));t=e;old=g
 ends.append(t);starts.append(last)
assert max(starts)<=min(ends) and W==12450 and C==220716841250
print(W,C,C/6000000)
