import json,math
from sqlalchemy import select
from .agents import VectorRecord
def audit_vectors(index,*,limit=1000):
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid audit limit")
    with index.db.transaction() as s:
        rows=list(s.execute(select(VectorRecord.key,VectorRecord.vector).where(VectorRecord.collection==index.collection).order_by(VectorRecord.key).limit(limit+1)))
    invalid=[]
    for key,raw in rows[:limit]:
        try:
            vector=json.loads(raw)
            if not isinstance(vector,list) or any(type(x) not in (int,float) or not math.isfinite(x) for x in vector):raise ValueError()
            index.normalize(vector)
        except (ValueError,TypeError,OverflowError,RecursionError):invalid.append(key)
    return {"checked":min(len(rows),limit),"invalid":invalid,"truncated":len(rows)>limit}

def validate_audit(report):
    if not isinstance(report,dict) or type(report.get("checked")) is not int or report["checked"]<0 or type(report.get("truncated")) is not bool or not isinstance(report.get("invalid"),list) or any(not isinstance(k,str) for k in report["invalid"]) or len(set(report["invalid"]))!=len(report["invalid"]) or len(report["invalid"])>report["checked"]:raise ValueError("Invalid audit report")
    return report

def valid_count(report):
    report=validate_audit(report)
    return report["checked"]-len(report["invalid"])

def invalid_count(report):
    return len(validate_audit(report)["invalid"])

def invalid_ratio(report):
    report=validate_audit(report)
    return invalid_count(report)/report["checked"] if report["checked"] else None

def audit_clean(report):
    report=validate_audit(report)
    return not report["truncated"] and not report["invalid"]

def require_clean_audit(report):
    if not audit_clean(report):raise ValueError("Vector audit incomplete or invalid")
    return report

def audit_summary(report):
    return {"checked":validate_audit(report)["checked"],"valid":valid_count(report),"invalid":invalid_count(report),"ratio":invalid_ratio(report),"complete":not report["truncated"]}

def audit_index_report(index,*,limit=1000):
    raw=audit_vectors(index,limit=limit)
    return {"summary":audit_summary(raw),"invalid_keys":tuple(raw["invalid"])}

def audit_changes(previous,current):
    a=set(validate_audit(previous)["invalid"]);b=set(validate_audit(current)["invalid"])
    return {"newly_flagged":tuple(sorted(b-a)),"no_longer_flagged":tuple(sorted(a-b)),"persisting":tuple(sorted(a&b))}

def require_invalid_budget(report,maximum):
    if type(maximum) is not int or maximum<0 or validate_audit(report)["truncated"] or invalid_count(report)>maximum:raise ValueError("Invalid vector budget exceeded or audit incomplete")
    return report
