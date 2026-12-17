def removed_operations(previous,current):
    methods=frozenset(("get","post","put","patch","delete","head","options","trace"))
    def operations(schema):
        return {(path,method):operation.get("operationId") for path,items in schema["paths"].items() for method,operation in items.items() if method in methods}
    old,new=operations(previous),operations(current)
    removed=sorted(old.keys()-new.keys())
    renamed=sorted(key for key in old.keys()&new.keys() if old[key]!=new[key])
    return {"removed":[{"path":p,"method":m} for p,m in removed],"renamed":[{"path":p,"method":m,"before":old[p,m],"after":new[p,m]} for p,m in renamed]}

def operation_map(schema):
    methods={"get","post","put","patch","delete","head","options","trace"}
    return {(path,method):op for path,items in schema["paths"].items() for method,op in items.items() if method in methods}

def added_operations(previous,current):
    return tuple(sorted(operation_map(current).keys()-operation_map(previous).keys()))

def response_codes(operation):
    return frozenset(operation.get("responses",{}))

def removed_responses(previous,current):
    a,b=operation_map(previous),operation_map(current)
    return {k:tuple(sorted(response_codes(a[k])-response_codes(b[k]))) for k in sorted(a.keys()&b.keys()) if response_codes(a[k])-response_codes(b[k])}

def required_parameters(operation):
    rows=operation.get("parameters",[])
    if any("$ref" in p for p in rows):raise ValueError("Resolve parameter references first")
    return frozenset((p["in"],p["name"]) for p in rows if p.get("required") is True)

def new_required_parameters(previous,current):
    a,b=operation_map(previous),operation_map(current)
    return {k:tuple(sorted(required_parameters(b[k])-required_parameters(a[k]))) for k in sorted(a.keys()&b.keys()) if required_parameters(b[k])-required_parameters(a[k])}

def required_body_changes(previous,current):
    a,b=operation_map(previous),operation_map(current)
    return tuple(k for k in sorted(a.keys()&b.keys()) if b[k].get("requestBody",{}).get("required") is True and a[k].get("requestBody",{}).get("required") is not True)

def contract_report(previous,current):
    return {**removed_operations(previous,current),"added":added_operations(previous,current),"removed_responses":removed_responses(previous,current),"new_required_parameters":new_required_parameters(previous,current),"required_bodies":required_body_changes(previous,current)}

def breaking_candidates(report):
    return tuple(k for k in ("removed","renamed","removed_responses","new_required_parameters","required_bodies") if report[k])

def require_no_detected_breaks(previous,current):
    report=contract_report(previous,current)
    if breaking_candidates(report):raise ValueError("Potential breaking API changes")
    return report
