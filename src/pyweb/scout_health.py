"""Read bounded index statistics for an explicitly authorized index."""
from .scout import MeiliEngine

def index_health(engine,actor,authorize):
    if not isinstance(engine,MeiliEngine) or not callable(authorize):
        raise TypeError("Engine and authorization policy required")
    if actor is None or authorize(actor,engine.index) is not True:
        raise PermissionError("Index access denied")
    data=engine._call("GET",f"/indexes/{engine.index}/stats")
    count,indexing=data.get("numberOfDocuments"),data.get("isIndexing")
    if type(count) is not int or not 0<=count<2**63 or type(indexing) is not bool:
        raise ValueError("Invalid provider statistics")
    distribution=data.get("fieldDistribution")
    if not isinstance(distribution,dict):
        raise ValueError("Invalid field distribution")
    fields={}
    for field in sorted(engine.fields):
        if field not in distribution:continue
        n=distribution[field]
        if type(n) is not int or not 0<=n<=count:raise ValueError("Invalid field count")
        fields[field]=n
    return {"index":engine.index,"documents":count,"indexing":indexing,"fields":fields}

def index_health_validate(report):
    if not isinstance(report,dict) or set(report)!={"index","documents","indexing","fields"} or not isinstance(report["index"],str) or not report["index"] or type(report["documents"]) is not int or not 0<=report["documents"]<2**63 or type(report["indexing"]) is not bool or not isinstance(report["fields"],dict) or len(report["fields"])>64 or any(not isinstance(k,str) or not k or type(v) is not int or not 0<=v<=report["documents"] for k,v in report["fields"].items()): raise ValueError("Invalid index report")
    return {**report,"fields":dict(report["fields"])}

def index_field_coverage(report):
    row=index_health_validate(report);n=row["documents"]
    return {k:v/n if n else None for k,v in row["fields"].items()}

def index_missing_fields(report,required):
    row=index_health_validate(report)
    if not isinstance(required,(list,tuple)) or len(required)>64 or any(not isinstance(k,str) or not k for k in required): raise ValueError("Invalid fields")
    return tuple(k for k in dict.fromkeys(required) if k not in row["fields"])

def index_low_coverage(report,thresholds):
    coverage=index_field_coverage(report)
    if not isinstance(thresholds,dict) or len(thresholds)>64 or any(not isinstance(k,str) or type(v) not in (int,float) or not 0<=v<=1 for k,v in thresholds.items()): raise ValueError("Invalid thresholds")
    return tuple(k for k,v in thresholds.items() if coverage.get(k) is None or coverage[k]<v)

def index_readiness(report,*,minimum_documents=1,required=(),thresholds=None):
    row=index_health_validate(report)
    if type(minimum_documents) is not int or minimum_documents<0: raise ValueError("Invalid minimum")
    missing=index_missing_fields(row,required);low=index_low_coverage(row,thresholds or {})
    return {"ready":not row["indexing"] and row["documents"]>=minimum_documents and not missing and not low,"missing":missing,"low_coverage":low,"indexing":row["indexing"]}

def require_index_ready(report,**policy):
    result=index_readiness(report,**policy)
    if not result["ready"]: raise ValueError("Index not ready")
    return result

def index_health_changes(before,after):
    a,b=map(index_health_validate,(before,after))
    if a["index"]!=b["index"]: raise ValueError("Different indexes")
    return {"document_delta":b["documents"]-a["documents"],"added_fields":tuple(sorted(b["fields"].keys()-a["fields"].keys())),"removed_fields":tuple(sorted(a["fields"].keys()-b["fields"].keys()))}

def index_health_batch(engines,actor,authorize):
    from .orm_tools import sync_call
    if not isinstance(engines,(tuple,list)) or not 1<=len(engines)<=100 or any(not isinstance(e,MeiliEngine) for e in engines) or len({e.index for e in engines})!=len(engines): raise ValueError("Invalid index inventory")
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,e.index) is not True for e in engines): raise PermissionError("Index access denied")
    return {e.index:index_health(e,actor,lambda a,i:True) for e in engines}

def index_health_summary(reports):
    if not isinstance(reports,dict) or len(reports)>100: raise ValueError("Invalid reports")
    rows={k:index_health_validate(v) for k,v in reports.items()}
    if any(k!=v["index"] for k,v in rows.items()): raise ValueError("Index mismatch")
    return {"indexes":len(rows),"documents":sum(r["documents"] for r in rows.values()),"indexing":tuple(k for k,r in rows.items() if r["indexing"])}

def index_health_gate(engines,actor,authorize,**policy):
    rows=index_health_batch(engines,actor,authorize)
    return {k:require_index_ready(v,**policy) for k,v in rows.items()}
