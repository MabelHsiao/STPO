"""Fixed-slot reconstruction only: same inputs, same slots, includes sorting/heap or dense matrix creation."""
import csv, time, heapq, statistics
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
R=Path(__file__).resolve().parent

def heap_assign(D,w,f,a):
 assigned=np.full(len(a),-1,dtype=int)
 for g in (0,1):
  ids=sorted(np.flatnonzero(f==g),key=lambda i:(-D[i],i));js=sorted(np.flatnonzero(a[:,0]==g),key=lambda j:(-a[j,1],j));assert len(ids)==len(js);hp=[];k=0
  for j in js:
   while k<len(ids) and D[ids[k]]>=a[j,1]:
    i=ids[k];heapq.heappush(hp,(int(w[i]),int(i)));k+=1
   assert hp;assigned[j]=heapq.heappop(hp)[1]
 return assigned

def dense_assign(D,w,f,a):
 eligible=(f[:,None]==a[None,:,0])&(D[:,None]>=a[None,:,1]);cost=np.where(eligible,-w[:,None]*(a[None,:,2]<=1440),np.inf);ii,jj=linear_sum_assignment(cost);assigned=np.full(len(a),-1,dtype=int);assigned[jj]=ii;return assigned
rows=[]
for case in ['I'+str(i) for i in range(1,8)]+[f'large_{n}_{seed}_het' for n in [448,896,1792] for seed in range(1,6)]:
 lines=(R/'inputs'/f'{case}.txt').read_text().splitlines();M,nh,nl=map(int,lines[0].split());D,w=np.array([list(map(int,x.split())) for x in lines[1:]]).T;f=np.repeat([0,1],[nh,nl]);solver='cbc' if case.startswith('I') else 'highs';a=np.array([[int(r[k]) for k in ('family','trackin','completion')] for r in csv.DictReader((R/'schedules'/f'{case}_M7_{solver}_TOU_min.csv').open())]);n=len(a)
 for repeat in range(5):
  results={}
  for label,func in ([('heap',heap_assign),('dense',dense_assign)] if repeat%2==0 else [('dense',dense_assign),('heap',heap_assign)]):
   start=time.perf_counter();ids=func(D,w,f,a);elapsed=time.perf_counter()-start;assert len(set(ids))==n and all(f[ids]==a[:,0]) and all(D[ids]>=a[:,1]);W=int(sum(w[ids][a[:,2]<=1440]));results[label]=(elapsed,W)
  assert results['heap'][1]==results['dense'][1]
  rows.append(dict(case=case,N=n,repeat=repeat+1,heap_sec=results['heap'][0],dense_sec=results['dense'][0],W=results['heap'][1],dense_cost_array_bytes=8*n*n))
with (R/'heap_benchmark.csv').open('w',newline='') as fh:
 writer=csv.DictWriter(fh,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
print(len(rows),'paired timing repetitions')
