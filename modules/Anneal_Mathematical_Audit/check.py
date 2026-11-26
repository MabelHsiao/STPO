import itertools as it, random, math, json, csv
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
R=Path(__file__).parent
rng=random.Random(20261124)
# P1: enumerate independently all machine sequences and compare earliest dispatch generation.
def timing(path,old,p,dc,dh):
 a=0;l=0; slots=[]
 for f in path:
  l=a; h=a+(0 if old==f else dc if f else dh);a=h+p;slots.append((f,h,a));old=f
 return l,a,slots
cnt=0; collections=0
for m in [2,3]:
 for n in range(0,5):
  words=[s for k in range(n+1) for s in it.product([0,1],repeat=k)]
  for init in it.product([0,1],repeat=m):
   for p,dc,dh in [(3,1,2),(3,4,1),(3,0,0)]:
    direct=set()
    def dfs(av,st,paths,k):
     if k==n:direct.add(tuple(paths));return
     for j in range(m):
      if av[j]!=min(av):continue
      for f in [0,1]:
       a=av.copy();s=st.copy();x=paths.copy();a[j]+=p+(0 if s[j]==f else dc if f else dh);s[j]=f;x[j]+=(f,);dfs(a,s,x,k+1)
    dfs([0]*m,list(init),[()]*m,0)
    candidate=set()
    for paths in it.product(words,repeat=m):
     if sum(map(len,paths))!=n:continue
     cnt+=1;v=[timing(path,old,p,dc,dh) for path,old in zip(paths,init)]
     if max(t[0] for t in v)<=min(t[1] for t in v):candidate.add(paths)
    assert direct==candidate;collections+=1
# P2/3/4: exact permutations vs sorted matching, greedy, LP. Includes tied slots and nonfull weights.
feas=0; perms=0; lp_cases=0; ncases=600
for trial in range(ncases):
 n=rng.randint(1,6);h=sorted(rng.randrange(0,9) for _ in range(n));D=[rng.randrange(0,11) for _ in range(n)];w=[rng.randrange(1,151) for _ in range(n)];T=rng.randrange(0,12);early=[x+2<=T for x in h]
 vals=[]
 for perm in it.permutations(range(n)):
  perms+=1
  if all(h[k]<=D[i] for k,i in enumerate(perm)):vals.append(sum(w[i] for k,i in enumerate(perm) if early[k]))
 assert bool(vals)==all(a<=b for a,b in zip(h,sorted(D)))
 if not vals:continue
 feas+=1;remaining=set(range(n));W=0
 for k in reversed(range(n)):
  eligible=[i for i in remaining if D[i]>=h[k]];assert eligible
  i=min(eligible,key=lambda i:w[i]) if not early[k] else max(eligible,key=lambda i:w[i]);remaining.remove(i);W+=w[i]*early[k]
 assert W==max(vals)
 # Aggregate slots by equal start; group jobs by weight and eligibility. Solve transportation LP.
 if lp_cases<150:
  from collections import Counter
  sc=Counter(h);gc=Counter((w[i],tuple(t for t in sc if t<=D[i])) for i in range(n));g=list(gc);s=list(sc);arcs=[(a,b) for a,k in enumerate(g) for b,t in enumerate(s) if t in k[1]]
  A=np.zeros((len(g)+len(s),len(arcs)));c=[]
  for j,(a,b) in enumerate(arcs):A[a,j]=1;A[len(g)+b,j]=1;c.append(-g[a][0]*(s[b]+2<=T))
  sol=linprog(c,A_eq=A,b_eq=list(gc.values())+list(sc.values()),bounds=(0,None),method='highs');assert sol.success and abs(sol.fun+W)<1e-6;assert np.max(np.abs(sol.x-np.round(sol.x)))<1e-6;lp_cases+=1
# P5: constructive feasibility and matching upper bound for all nL=0..15, every integer cooling 0..120.
construct=0
for dc in range(121):
 for nL in range(16):
  k=math.ceil(nL/3);left=nL;paths=[];prefix=[]
  for m in range(5):
   l=min(left,3);left-=l;length=4 if (l==0 or dc<=48) else 3;path=[1]*l+[0]*(length-l);paths.append(path);prefix.append(timing(path,0,338,dc,40))
  assert max(v[0] for v in prefix)<=min(v[1] for v in prefix)
  hleft=20-sum(p.count(0) for p in paths);assert hleft>=0
  av=[v[1] for v in prefix]
  for _ in range(hleft):
   j=min(range(5),key=lambda j:av[j]);paths[j].append(0);av[j]=timing(paths[j],0,338,dc,40)[1]
  v=[timing(p,0,338,dc,40) for p in paths];assert max(t[0] for t in v)<=min(t[1] for t in v)
  slots=[s for t in v for s in t[2]];assert len(slots)==20+nL and sum(f for f,h,e in slots)==nL
  assert all(h<=(800 if f else 2880) for f,h,e in slots)
  W=150*sum(e<=1440 for f,h,e in slots);assert W==150*(20-(k if dc>48 else 0));construct+=1
out={'P1_candidate_path_tuples':cnt,'P1_configurations':collections,'P2_P3_cases':ncases,'P2_P3_feasible_cases':feas,'P2_P3_permutations_checked':perms,'P4_transport_LP_cases':lp_cases,'P5_constructive_cases':construct}
(R/'small_checks.json').write_text(json.dumps(out,indent=2));print(out)
