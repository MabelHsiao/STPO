"""Replay archived I7 optimum using the unchanged NSGA-II decoder.
Usage: python decoder_replay/I7_decoder_replay.py
Requires Python 3 and a C++17 compiler (g++). No optimisation is run.
"""
import collections,csv,io,json,subprocess,sys,tempfile,zipfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
z=root/'modules/IJPR_v8_M7_TOU_Validation/v8_study'
fair=root/'modules/Anneal_Fair_Method_Benchmark/anneal_fair_benchmark'
rows=list(csv.DictReader((z/'schedules/I7_M7_cbc_TOU_min.csv').open()))
paths=collections.defaultdict(list)
for r in rows:
 r={k:int(v) for k,v in r.items()};paths[r['machine']].append(r)
starts=[];finals={}
for m,rs in paths.items():
 av=0;f=0
 for r in sorted(rs,key=lambda r:r['trackin']):
  new=r['family'];delta=0 if f==new else 103 if new else 40
  assert r['trackin']==av+delta and r['completion']==r['trackin']+338
  starts.append((av,m,new));av=r['completion'];f=new
 finals[m]=av
cut=max(a for a,m,f in starts);last={m for a,m,f in starts if a==cut};assert min(finals.values())>=cut
order=sorted(paths,key=lambda m:(m not in last,m));idx={m:i for i,m in enumerate(order)}
seq=''.join(str(f) for a,m,f in sorted(starts,key=lambda r:(r[0],idx[r[1]])))
av=[0]*len(paths);st=[0]*len(paths);slots=[[],[]]
for ch in seq:
 f=int(ch);k=min(range(len(av)),key=lambda i:av[i]);a=av[k];b=a+(0 if st[k]==f else 103 if f else 40);e=b+338
 slots[f].append(b);av[k]=e;st[k]=f
for f in (0,1):assert sorted(slots[f])==sorted(r['trackin'] for rs in paths.values() for r in rs if r['family']==f)
with tempfile.TemporaryDirectory() as t:
 t=Path(t);(t/'heuristics.cpp').write_bytes((fair/'heuristics.cpp').read_bytes())
 (t/'replay.cpp').write_text('''#define main old_main
#include "heuristics.cpp"
#undef main
int main(){cin>>M>>nh>>nl;N=nh+nl;for(int f=0;f<2;f++){int n=f?nl:nh;for(int i=0;i<n;i++){int a,b;cin>>a>>b;d[f].push_back(a);w[f].push_back(b);}}pref.resize(N*441+1);for(int t=0;t+1<(int)pref.size();t++){int u=t%1440;pref[t+1]=pref[t]+(u<540?218:u>=960&&u<1320?805:502);}string s;cin>>s;auto r=eval(s);cout<<r.v<<","<<r.m<<","<<r.c<<"\\n";}
''')
 subprocess.run(['g++','-O2','-std=c++17',str(t/'replay.cpp'),'-o',str(t/'replay')],check=True,capture_output=True)
 inp=(z/'inputs/I7.txt').read_text()+'\n'+seq+'\n'
 s=subprocess.check_output([str(t/'replay')],input=inp,text=True).strip()
 assert s=='0,12450,220716841250',s
print(json.dumps(dict(furnaces=len(paths),batches=len(seq),last_service_start=cut,minimum_terminal_completion=min(finals.values()),machine_order=order,thermal_family_sequence=seq,trackin_multisets_identical=True,original_CPP_eval_output=s,throughput=12450,cost_NTD=220716841250/6000000),indent=2))
