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
    if type(k) is not int or not 1<=k<=100: raise ValueError("Invalid cutoff")
    rows=list(islice(cases,maximum+1))
    if not rows or len(rows)>maximum: raise ValueError("Invalid evaluation inventory")
    prepared=[]
    for query,relevant in rows:
        if not isinstance(query,str) or not query.strip() or len(query)>4096 or isinstance(relevant,(str,bytes)):
            raise ValueError("Invalid query")
        ids=list(islice(relevant,1001))
        if not 1<=len(ids)<=1000 or any(not isinstance(i,str) or not i.strip() or len(i)>256 or not i.isprintable() for i in ids):
            raise ValueError("Invalid relevance labels")
        prepared.append((query,tuple(ids)))
    def bounded(search):
        def checked(query,limit):
            rows=list(islice(search(query,limit=limit),limit))
            if any(not isinstance(row,dict) or not isinstance(row.get("id"),str)
                   or not row["id"].strip() or len(row["id"])>256
                   or not row["id"].isprintable() for row in rows):
                raise ValueError("Invalid provider result")
            return rows
        return checked
    left=evaluate(prepared,bounded(baseline),k=k)
    right=evaluate(prepared,bounded(candidate),k=k)
    delta={m:right[m]-left[m] for m in METRICS}
    failed=tuple(m for m in METRICS if delta[m]<-tolerances[m]-1e-12)
    return {"baseline":left,"candidate":right,"delta":delta,"failed":failed,"ready":not failed}

def retrieval_case_inventory(cases,*,maximum=1000):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid budget")
    rows=tuple(islice(cases,maximum+1))
    if not 1<=len(rows)<=maximum: raise ValueError("Invalid inventory")
    result=[];seen=set()
    for query,relevant in rows:
        if not isinstance(query,str) or not query.strip() or len(query)>4096 or query in seen or isinstance(relevant,(str,bytes)): raise ValueError("Invalid query")
        labels=tuple(islice(relevant,1001))
        if not 1<=len(labels)<=1000 or any(not isinstance(v,str) or not v.strip() or len(v)>256 or not v.isprintable() for v in labels) or len(set(labels))!=len(labels): raise ValueError("Invalid labels")
        seen.add(query);result.append((query,labels))
    return tuple(result)

def retrieval_case_digest(cases,**limits):
    import json,hashlib
    return hashlib.sha256(json.dumps(retrieval_case_inventory(cases,**limits),separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def retrieval_case_split(cases,*,train_count):
    rows=retrieval_case_inventory(cases)
    if type(train_count) is not int or not 1<=train_count<len(rows): raise ValueError("Invalid split")
    return rows[:train_count],rows[train_count:]

def retrieval_cutoffs(values):
    if not isinstance(values,(list,tuple)) or not 1<=len(values)<=10 or any(type(v) is not int or not 1<=v<=100 for v in values) or len(set(values))!=len(values): raise ValueError("Invalid cutoffs")
    return tuple(sorted(values))

def compare_retrieval_cutoffs(cases,baseline,candidate,*,cutoffs=(1,5,10),tolerances=None):
    rows=retrieval_case_inventory(cases)
    return {k:compare_retrieval(rows,baseline,candidate,k=k,tolerances=tolerances) for k in retrieval_cutoffs(cutoffs)}

def retrieval_require_regression_free(report):
    if not isinstance(report,dict) or report.get("ready") is not True or report.get("failed")!=(): raise ValueError("Retrieval regression")
    return report

def retrieval_require_cutoffs(reports):
    if not isinstance(reports,dict) or not reports: raise ValueError("Invalid reports")
    for report in reports.values(): retrieval_require_regression_free(report)
    return reports

def retrieval_minimum_metrics(report,minimums):
    if not isinstance(minimums,dict) or not minimums.keys()<=set(METRICS) or any(type(v) not in (int,float) or not isfinite(v) or not 0<=v<=1 for v in minimums.values()): raise ValueError("Invalid minimums")
    values=report["candidate"]
    return tuple(k for k,v in minimums.items() if values[k]<v)

def retrieval_release_gate(cases,baseline,candidate,*,cutoffs=(1,5),minimums=None,tolerances=None):
    reports=compare_retrieval_cutoffs(cases,baseline,candidate,cutoffs=cutoffs,tolerances=tolerances)
    failed={k:tuple(dict.fromkeys((*row["failed"],*retrieval_minimum_metrics(row,minimums or {})))) for k,row in reports.items()}
    return {"ready":not any(failed.values()),"failed":failed,"reports":reports}

def retrieval_case_summary(cases):
    rows=retrieval_case_inventory(cases)
    return {"cases":len(rows),"labels":sum(len(ids) for _,ids in rows),"unique_labels":len({v for _,ids in rows for v in ids})}
