from pathlib import Path
from functools import lru_cache
import subprocess,csv
R=Path(__file__).resolve().parent
raw=(R/'core_input.txt').read_text().splitlines()
rows=[]
@lru_cache(None)
def get(d):
    inp=raw[0]+'\n'+'\n'.join(f'{int(x.split()[0])-d} {x.split()[1]}' for x in raw[1:])+'\n'
    line=subprocess.check_output([str(R/'tecs_bnb'),'4','10000000'],input=inp,text=True).strip().split(',')
    assert line[1]=='1',(d,line)
    w,c=int(line[8]),int(line[9]);rows.append([d,w,c,line[2],line[11],line[12]]);return w,c

def subdivide(a,b):
    if get(a)==get(b):return [(a,b,*get(a))]
    m=(a+b)//2;return subdivide(a,m)+subdivide(m+1,b)
segments=[]
assert get(446)[0]>=0 and get(447)[0]==-1
for a,b,w,c in subdivide(0,446):
    if segments and segments[-1][1]+1==a and segments[-1][2:]==[w,c]:segments[-1][1]=b
    else:segments.append([a,b,w,c])
with open(R/'exact_buffer_frontier.csv','w',newline='') as f:
    out=csv.writer(f);out.writerow(['buffer_min','buffer_max','moves','cost_units','cost']);out.writerows([*s,s[-1]/6000000] for s in segments)
with open(R/'exact_buffer_checks.csv','w',newline='') as f:
    out=csv.writer(f);out.writerow(['buffer','moves','cost_units','nodes','seconds','thermal_pattern']);out.writerows(sorted(rows))
print(segments,len(rows))
