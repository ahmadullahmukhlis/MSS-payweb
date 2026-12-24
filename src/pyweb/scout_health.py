"""Read bounded index statistics for an explicitly authorized index."""
from .scout import MeiliEngine
from .orm_tools import sync_call

def index_health(engine,actor,authorize):
    if not isinstance(engine,MeiliEngine) or not callable(authorize):
        raise TypeError("Engine and authorization policy required")
    if actor is None or sync_call(authorize,actor,engine.index) is not True:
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


def index_fleet_readiness(engines,actor,authorize,*,policies):
    """Evaluate independently configured index policies after full authorization.

    Provider failures are represented as unavailable, never as healthy.
    """
    if (not isinstance(engines,(tuple,list)) or not 1<=len(engines)<=100
            or any(not isinstance(e,MeiliEngine) for e in engines)):
        raise ValueError("Invalid index inventory")
    registry={e.index:e for e in engines}
    if len(registry)!=len(engines) or not isinstance(policies,dict) or set(policies)!=set(registry):
        raise ValueError("Invalid policy inventory")
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,k) is not True for k in registry):
        raise PermissionError("Index access denied")
    checked={}
    for key,policy in policies.items():
        if not isinstance(policy,dict) or not set(policy)<={"minimum_documents","required","thresholds"}:
            raise ValueError("Invalid index policy")
        minimum=policy.get("minimum_documents",1)
        required=policy.get("required",())
        thresholds=policy.get("thresholds",{})
        empty={"index":key,"documents":0,"indexing":False,"fields":{}}
        index_readiness(empty,minimum_documents=minimum,required=required,thresholds=thresholds)
        if not isinstance(thresholds,dict) or not set(required)<=registry[key].fields or not set(thresholds)<=registry[key].fields:
            raise ValueError("Unknown index field")
        checked[key]={"minimum_documents":minimum,"required":tuple(required),"thresholds":dict(thresholds)}
    result={}
    for key,engine in registry.items():
        try:
            report=index_health(engine,actor,lambda *_:True)
            result[key]={"available":True,**index_readiness(report,**checked[key]),"documents":report["documents"]}
        except Exception as exc:
            result[key]={"available":False,"ready":False,"error_type":type(exc).__name__}
    return {"ready":all(row["ready"] for row in result.values()),"indexes":result,
            "unready":tuple(k for k,v in result.items() if not v["ready"])}
