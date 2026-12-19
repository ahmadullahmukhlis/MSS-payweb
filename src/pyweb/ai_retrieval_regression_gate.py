"""Compare baseline and candidate search providers on the same bounded corpus."""
from itertools import islice
from math import isfinite
from .ai_retrieval_evaluation import evaluate
METRICS=("precision_at_k","recall_at_k","mrr")
def compare_retrieval(cases,baseline,candidate,*,k=5,tolerances=None,maximum=1000):
    if not callable(baseline) or not callable(candidate) or type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid evaluation policy")
    tolerances=dict.fromkeys(METRICS,0.0) if tolerances is None else tolerances
    if not isinstance(tolerances,dict) or set(tolerances)!=set(METRICS) or any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in tolerances.values()):
        raise ValueError("Invalid regression tolerances")
    rows=list(islice(cases,maximum+1))
    if not rows or len(rows)>maximum: raise ValueError("Invalid evaluation inventory")
    prepared=[]
    for query,relevant in rows:
        if not isinstance(query,str) or not query.strip() or len(query)>4096 or isinstance(relevant,str):
            raise ValueError("Invalid query")
        ids=list(islice(relevant,1001))
        if not 1<=len(ids)<=1000 or any(not isinstance(i,str) or not i for i in ids):
            raise ValueError("Invalid relevance labels")
        prepared.append((query,tuple(ids)))
    def bounded(search):
        return lambda query,limit: list(islice(search(query,limit=limit),limit))
    left=evaluate(prepared,bounded(baseline),k=k)
    right=evaluate(prepared,bounded(candidate),k=k)
    delta={m:right[m]-left[m] for m in METRICS}
    failed=tuple(m for m in METRICS if delta[m]<-tolerances[m]-1e-12)
    return {"baseline":left,"candidate":right,"delta":delta,"failed":failed,"ready":not failed}
