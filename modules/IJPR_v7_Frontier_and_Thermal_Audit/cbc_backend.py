import ctypes as C
from pathlib import Path
import importlib.util
import numpy as np
from scipy.sparse import csc_matrix,vstack
from scipy.optimize import OptimizeResult
lib=C.CDLL(str(Path(importlib.util.find_spec('casadi').origin).parent/'libCbcSolver.so')); P=C.c_void_p; I=C.c_int; D=C.c_double; S=C.c_char_p; DP=C.POINTER(D); IP=C.POINTER(I)
def bind(n,r,*a):
 f=getattr(lib,'Cbc_'+n);f.restype=r;f.argtypes=list(a);return f
new=bind('newModel',P); delete=bind('deleteModel',None,P); version=bind('getVersion',S)
load=bind('loadProblem',None,P,I,I,IP,IP,DP,DP,DP,DP,DP,DP)
integer=bind('setInteger',None,P,I); param=bind('setParameter',None,P,S,S); limit=bind('setMaximumSeconds',None,P,D); gap=bind('setAllowableGap',None,P,D); relgap=bind('setAllowableFractionGap',None,P,D); log=bind('setLogLevel',None,P,I)
solve=bind('solve',I,P); optimal=bind('isProvenOptimal',I,P); infeasible=bind('isProvenInfeasible',I,P); best=bind('bestSolution',DP,P); col=bind('getColSolution',DP,P); bound=bind('getBestPossibleObjValue',D,P); nodes=bind('getNodeCount',I,P); status=bind('status',I,P); secondary=bind('secondaryStatus',I,P)
def milp(c,*,integrality,bounds,constraints,options):
 n=len(c); A=vstack([csc_matrix(con.A) for con in constraints],format='csc'); A.sort_indices(); m=A.shape[0]
 def ints(a):return np.ascontiguousarray(a,dtype=np.int32)
 def dbl(a):return np.ascontiguousarray(a,dtype=np.float64)
 starts=ints(A.indptr); inds=ints(A.indices); data=dbl(A.data); lb=dbl(np.broadcast_to(bounds.lb,(n,)));ub=dbl(np.broadcast_to(bounds.ub,(n,))); cc=dbl(c)
 lo=dbl(np.concatenate([np.broadcast_to(con.lb,(csc_matrix(con.A).shape[0],)) for con in constraints]));hi=dbl(np.concatenate([np.broadcast_to(con.ub,(csc_matrix(con.A).shape[0],)) for con in constraints]));lo=np.maximum(lo,-1e100);hi=np.minimum(hi,1e100)
 model=new()
 try:
  load(model,n,m,starts.ctypes.data_as(IP),inds.ctypes.data_as(IP),*[a.ctypes.data_as(DP) for a in [data,lb,ub,cc,lo,hi]])
  for j in np.flatnonzero(integrality):integer(model,int(j))
  log(model,0);limit(model,float(options.get('time_limit',600)));gap(model,0.);relgap(model,0.)
  for k,v in [('threads','1'),('randomSeed','1'),('randomCbcSeed','1'),('integerTolerance','1e-7'),('primalTolerance','1e-7')]:param(model,k.encode(),v.encode())
  if not options.get('presolve',True):param(model,b'presolve',b'off');param(model,b'preprocess',b'off')
  solve(model); s=0 if optimal(model) else 2 if infeasible(model) else 1 if status(model)==1 else 4
  ptr=best(model);ptr=col(model) if not ptr and s==0 else ptr
  x=np.ctypeslib.as_array(ptr,shape=(n,)).copy() if ptr else None; f=float(c@x) if x is not None else None; b=float(bound(model));g=abs(f-b)/max(abs(f),1e-10) if f is not None else None
  return OptimizeResult(status=s,message=f'CBC status={status(model)} secondary={secondary(model)}',x=x,fun=f,mip_dual_bound=b,mip_gap=g,mip_node_count=nodes(model))
 finally:delete(model)
