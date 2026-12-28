"""Audit OpenAPI operation identifiers without exposing operation payloads."""
from collections import Counter
from itertools import islice
from collections.abc import Mapping
import re

METHODS=frozenset(("get","post","put","patch","delete","head","options","trace"))

def _identity(value):
    if not isinstance(value,str) or not 1<=len(value)<=256 or not value.strip() or not value.isprintable():
        raise ValueError("Missing or invalid operation ID")
    return value

def operation_inventory(app,*,maximum=10000):
    if type(maximum) is not int or not 1<=maximum<=100000:raise ValueError("Invalid operation budget")
    schema=app.openapi()
    if not isinstance(schema,dict) or not isinstance(schema.get("paths"),dict):raise ValueError("Invalid OpenAPI paths")
    paths=schema["paths"]
    if len(paths)>maximum:raise ValueError("Path inventory exceeded")
    rows=[]
    for path,operations in paths.items():
        if not isinstance(path,str) or not path.startswith("/") or len(path)>4096 or not path.isprintable() or not isinstance(operations,dict):raise ValueError("Invalid OpenAPI path")
        for method,operation in operations.items():
            if method not in METHODS:continue
            if len(rows)>=maximum:raise ValueError("Operation inventory exceeded")
            if not isinstance(operation,dict):raise ValueError("Invalid operation")
            identity=_identity(operation.get("operationId"))
            tags=operation.get("tags",())
            if not isinstance(tags,(tuple,list)) or len(tags)>100 or any(not isinstance(t,str) or not t.strip() or len(t)>256 or not t.isprintable() for t in tags):
                raise ValueError("Invalid operation tags")
            rows.append({"id":identity,"path":path,"method":method.upper(),"tags":tuple(tags)})
    return tuple(rows)

def _duplicates(rows):
    seen={};duplicates={}
    for row in rows:
        identity=row["id"];location=(row["method"],row["path"])
        if identity in seen:duplicates.setdefault(identity,[seen[identity]]).append(location)
        else:seen[identity]=location
    return duplicates

def audit_operation_ids(app,*,maximum=10000):
    return _duplicates(operation_inventory(app,maximum=maximum))

def require_unique_operations(app,*,maximum=10000):
    if audit_operation_ids(app,maximum=maximum):raise ValueError("Duplicate OpenAPI operation IDs")

def operation_ids(app):
    return tuple(sorted({row["id"] for row in operation_inventory(app)}))

def operation_locations(app,identity):
    return tuple((r["method"],r["path"]) for r in operation_inventory(app) if r["id"]==_identity(identity))

def operations_by_tag(app,tag):
    if not isinstance(tag,str) or not tag.strip() or len(tag)>256:raise ValueError("Invalid tag")
    return tuple(r["id"] for r in operation_inventory(app) if tag in r["tags"])

def operation_method_counts(app):
    return dict(Counter(r["method"] for r in operation_inventory(app)))

def _invalid(ids,max_length):
    if type(max_length) is not int or not 1<=max_length<=512:raise ValueError("Invalid ID limit")
    return tuple(i for i in sorted(ids) if len(i)>max_length or not re.fullmatch("[A-Za-z_][A-Za-z0-9_]*",i))

def invalid_operation_names(app,*,max_length=128):
    return _invalid(operation_ids(app),max_length)

def _required(required):
    if isinstance(required,(str,bytes,Mapping)):raise ValueError("Invalid required operation IDs")
    try:rows=tuple(islice(iter(required),10001))
    except TypeError:raise ValueError("Invalid required operation IDs") from None
    if len(rows)>10000:raise ValueError("Required operation inventory exceeded")
    return {_identity(v) for v in rows}

def missing_operation_ids(app,required):
    return tuple(sorted(_required(required)-set(operation_ids(app))))

def operation_id_changes(previous,current):
    a=set(operation_ids(previous));b=set(operation_ids(current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def operation_report(app,*,required=(),max_length=128,maximum=10000):
    rows=operation_inventory(app,maximum=maximum);ids={row["id"] for row in rows}
    return {"count":len(rows),"duplicates":_duplicates(rows),"invalid":_invalid(ids,max_length),"missing":tuple(sorted(_required(required)-ids))}

def require_operation_policy(app,**options):
    report=operation_report(app,**options)
    if any(report[k] for k in ("duplicates","invalid","missing")):raise ValueError("Operation ID policy failed")
    return report

def operation_location_changes(previous,current,*,maximum=10000):
    """Detect retained operation IDs whose HTTP method or path changes."""
    def locations(app):
        rows=operation_inventory(app,maximum=maximum)
        if _duplicates(rows):raise ValueError("Duplicate OpenAPI operation IDs")
        return {r["id"]:(r["method"],r["path"]) for r in rows}
    a,b=locations(previous),locations(current)
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),
            "moved":{k:{"previous":a[k],"current":b[k]} for k in sorted(a.keys()&b.keys()) if a[k]!=b[k]}}

def require_operation_compatibility(previous,current,*,maximum=10000):
    report=operation_location_changes(previous,current,maximum=maximum)
    if report["removed"] or report["moved"]:raise ValueError("Operation compatibility failed")
    return report
