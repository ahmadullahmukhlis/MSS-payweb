"""Audit OpenAPI operation identifiers without exposing operation payloads."""
METHODS=frozenset(("get","post","put","patch","delete","head","options","trace"))
def audit_operation_ids(app,*,maximum=10000):
    if type(maximum) is not int or not 1<=maximum<=100000:
        raise ValueError("Invalid operation budget")
    schema=app.openapi()
    if not isinstance(schema,dict) or not isinstance(schema.get("paths"),dict):
        raise ValueError("Invalid OpenAPI paths")
    seen={}
    duplicates={}
    count=0
    for path,operations in schema["paths"].items():
        if not isinstance(path,str) or not path.startswith("/") or not isinstance(operations,dict):
            raise ValueError("Invalid OpenAPI path")
        for method,operation in operations.items():
            if method not in METHODS: continue
            count+=1
            if count>maximum: raise ValueError("Operation inventory exceeded")
            if not isinstance(operation,dict): raise ValueError("Invalid operation")
            identity=operation.get("operationId")
            if not isinstance(identity,str) or not 1<=len(identity)<=256 or not identity.strip() or not identity.isprintable():
                raise ValueError("Missing or invalid operation ID")
            location=(method.upper(),path)
            if identity in seen: duplicates.setdefault(identity,[seen[identity]]).append(location)
            else: seen[identity]=location
    return duplicates
def require_unique_operations(app,*,maximum=10000):
    if audit_operation_ids(app,maximum=maximum): raise ValueError("Duplicate OpenAPI operation IDs")

def operation_inventory(app):
    audit_operation_ids(app)
    rows=[]
    for path,items in app.openapi()["paths"].items():
        for method,op in items.items():
            if method not in ("get","post","put","patch","delete","head","options","trace"):continue
            identity=op.get("operationId")
            if not isinstance(identity,str) or not identity:raise ValueError("Missing operation ID")
            rows.append({"id":identity,"path":path,"method":method.upper(),"tags":tuple(op.get("tags",()))})
    return tuple(rows)

def operation_ids(app):
    return tuple(sorted({row["id"] for row in operation_inventory(app)}))

def operation_locations(app,identity):
    return tuple((r["method"],r["path"]) for r in operation_inventory(app) if r["id"]==identity)

def operations_by_tag(app,tag):
    return tuple(r["id"] for r in operation_inventory(app) if tag in r["tags"])

def operation_method_counts(app):
    from collections import Counter
    return dict(Counter(r["method"] for r in operation_inventory(app)))

def invalid_operation_names(app,*,max_length=128):
    import re
    if type(max_length) is not int or not 1<=max_length<=512:raise ValueError("Invalid ID limit")
    return tuple(i for i in operation_ids(app) if len(i)>max_length or not re.fullmatch("[A-Za-z_][A-Za-z0-9_]*",i))

def missing_operation_ids(app,required):
    return tuple(sorted(set(required)-set(operation_ids(app))))

def operation_id_changes(previous,current):
    a=set(operation_ids(previous));b=set(operation_ids(current))
    return {"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}

def operation_report(app,*,required=(),max_length=128):
    return {"count":len(operation_inventory(app)),"duplicates":audit_operation_ids(app),"invalid":invalid_operation_names(app,max_length=max_length),"missing":missing_operation_ids(app,required)}

def require_operation_policy(app,**options):
    report=operation_report(app,**options)
    if any(report[k] for k in ("duplicates","invalid","missing")):raise ValueError("Operation ID policy failed")
    return report
