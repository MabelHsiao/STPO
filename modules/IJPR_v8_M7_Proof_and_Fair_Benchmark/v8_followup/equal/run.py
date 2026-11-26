from pathlib import Path
import sys,subprocess,time,csv,heapq,collections
R=Path(__file__).resolve().parent;case=sys.argv[1];lines=(R/f'{case}.txt').read_text().splitlines();M,nh,nl=map(int,lines[0].split());data=[tuple(map(int,x.split())) for x in lines[1:]];ref={'I5':(4950,13289.2621666667),'I6':(6150,18495.1560416667),'I7':(12450,36786.1402083333)}[case]
def verify(pat):
 av=[0]*M;old=[0]*M;hs=[[],[]];C=0;W=0;starts=[0]*M
 def rate(t):
  t%=1440;return 218 if t<540 else 805 if 960<=t<1320 else 502
 assert len(pat)==len(data) and pat.count('0')==nh and pat.count('1')==nl
 for ch in pat:
  g=int(ch);m=min(range(M),key=lambda i:av[i]);t=av[m];starts[m]=t;h=t+(0 if g==old[m] else 103 if g else 40);e=h+338;C+=(2000 if g else 27000)*sum(map(rate,range(t,h)))+9750*sum(map(rate,range(h,e)));hs[g].append(h);av[m]=e;old[m]=g
 assert max(starts)<=min(av)
 for g,ds in enumerate((data[:nh],data[nh:])):
  ds=sorted(ds,reverse=True);heap=[];k=0
  for h in sorted(hs[g],reverse=True):
   while k<len(ds) and ds[k][0]>=h:heapq.heappush(heap,ds[k][1]);k+=1
   assert heap;w=heapq.heappop(heap);W+=w*(h+338<=1440)
 return W,C
with (R/f'{case}_runs.csv').open('w',newline='') as f:
 wr=csv.writer(f);wr.writerow(['case','seed','budget','wall_sec','search_sec','within_budget','violation','moves','cost_num','cost','verified','primary_hit','lex_hit','pattern']);f.flush()
 for seed in range(1,31):
  start=time.perf_counter();raw=subprocess.check_output([str(R/'heuristics_timed'),'1',str(seed),'1.85'],input='\n'.join(lines)+'\n',text=True);_,s,v,w,c,sec,pat=raw.splitlines()[-1].split(',');v,w,c=int(v),int(w),int(c);verified=False
  if v==0:assert verify(pat)==(w,c);verified=True
  wall=time.perf_counter()-start;ok=verified and wall<=2;wr.writerow([case,seed,2,wall,sec,wall<=2,v,w,c,c/6000000,verified,ok and w==ref[0],ok and w==ref[0] and abs(c/6000000-ref[1])<1e-5,pat]);f.flush()
 print(case,'done',flush=True)
