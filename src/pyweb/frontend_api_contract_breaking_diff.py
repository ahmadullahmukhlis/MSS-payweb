def removed_operations(previous,current):
    methods=frozenset(("get","post","put","patch","delete","head","options","trace"))
    def operations(schema):
        return {(path,method):operation.get("operationId") for path,items in schema["paths"].items() for method,operation in items.items() if method in methods}
    old,new=operations(previous),operations(current)
    removed=sorted(old.keys()-new.keys())
    renamed=sorted(key for key in old.keys()&new.keys() if old[key]!=new[key])
    return {"removed":[{"path":p,"method":m} for p,m in removed],"renamed":[{"path":p,"method":m,"before":old[p,m],"after":new[p,m]} for p,m in renamed]}


def breaking_changes(previous,current):
    """Compare inline operation parameters and response-code declarations.

    References are not resolved; request-body schemas are not compared.
    """
    result=removed_operations(previous,current)
    methods={"get","post","put","patch","delete","head","options","trace"}
    required=[];responses=[];bodies=[]
    def params(items,operation):
        out={}
        for p in [*items.get("parameters",[]),*operation.get("parameters",[])]:
            if "$ref" in p:continue
            out[(p["in"],p["name"])]=p.get("required") is True
        return out
    for path in sorted(previous["paths"].keys()&current["paths"].keys()):
        old,new=previous["paths"][path],current["paths"][path]
        for method in sorted(old.keys()&new.keys()&methods):
            a,b=old[method],new[method]
            before,after=params(old,a),params(new,b)
            for location,name in sorted(after):
                if after[location,name] and not before.get((location,name),False):
                    required.append({"path":path,"method":method,"in":location,"name":name})
            for status in sorted(a.get("responses",{}).keys()-b.get("responses",{}).keys()):
                responses.append({"path":path,"method":method,"status":status})
            if b.get("requestBody",{}).get("required") is True and a.get("requestBody",{}).get("required") is not True:
                bodies.append({"path":path,"method":method})
    return {**result,"required_parameters":required,"removed_responses":responses,"required_bodies":bodies}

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
    def effective(schema,key,operation):
        path,_=key
        rows=[*schema["paths"][path].get("parameters",[]),*operation.get("parameters",[])]
        if any("$ref" in p for p in rows):raise ValueError("Resolve parameter references first")
        return required_parameters({"parameters":list({(p["in"],p["name"]):p for p in rows}.values())})
    out={}
    for k in sorted(a.keys()&b.keys()):
        diff=effective(current,k,b[k])-effective(previous,k,a[k])
        if diff:out[k]=tuple(sorted(diff))
    return out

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

def _validated_operations(schema,maximum):
    if type(maximum) is not int or not 1<=maximum<=10000 or not isinstance(schema,dict) or not isinstance(schema.get("paths"),dict) or len(schema["paths"])>maximum:raise ValueError("Invalid API inventory")
    methods={"get","post","put","patch","delete","head","options","trace"}
    result={}
    for path,items in schema["paths"].items():
        if not isinstance(path,str) or not path.startswith("/") or len(path)>4096 or not isinstance(items,dict):raise ValueError("Invalid path")
        for method,operation in items.items():
            if method not in methods:continue
            if len(result)>=maximum or not isinstance(operation,dict):raise ValueError("Invalid operation inventory")
            result[path,method]=operation
    return result

def _parameters(schema,key,operation):
    path,_=key
    rows={}
    for group in (schema["paths"][path].get("parameters",[]),operation.get("parameters",[])):
        if not isinstance(group,list) or len(group)>100:raise ValueError("Invalid parameters")
        seen=set()
        for row in group:
            if not isinstance(row,dict) or "$ref" in row:raise ValueError("Resolve parameter references first")
            identity=(row.get("in"),row.get("name"))
            if not isinstance(identity[0],str) or identity[0] not in ("query","path","header","cookie") or not isinstance(identity[1],str) or not identity[1] or identity in seen:raise ValueError("Invalid parameter")
            seen.add(identity);rows[identity]=row
    return rows

def _media_types(operation,key):
    row=operation.get(key,{})
    if not isinstance(row,dict) or "$ref" in row:raise ValueError("Resolve body references first")
    content=row.get("content",{})
    if not isinstance(content,dict) or len(content)>100 or any(not isinstance(k,str) for k in content):raise ValueError("Invalid content")
    return set(content)

def extended_contract_report(previous,current,*,maximum=10000):
    """Check additional inline contract changes without claiming full JSON Schema compatibility."""
    a,b=(_validated_operations(s,maximum) for s in (previous,current))
    removed_params={};type_changes={};request_media={};response_media={}
    for key in sorted(a.keys()&b.keys()):
        old,new=_parameters(previous,key,a[key]),_parameters(current,key,b[key])
        removed=tuple(sorted(old.keys()-new.keys()))
        if removed:removed_params[key]=removed
        changed=[]
        for name in sorted(old.keys()&new.keys()):
            before,after=old[name].get("schema",{}),new[name].get("schema",{})
            if not isinstance(before,dict) or not isinstance(after,dict) or "$ref" in before or "$ref" in after:raise ValueError("Resolve parameter schemas first")
            if before.get("type")!=after.get("type") or before.get("format")!=after.get("format"):changed.append(name)
        if changed:type_changes[key]=tuple(changed)
        lost=_media_types(a[key],"requestBody")-_media_types(b[key],"requestBody")
        if lost:request_media[key]=tuple(sorted(lost))
        before,after=a[key].get("responses",{}),b[key].get("responses",{})
        if not isinstance(before,dict) or not isinstance(after,dict) or len(before)>100 or len(after)>100:raise ValueError("Invalid responses")
        for code in sorted(before.keys()&after.keys()):
            lost=_media_types({"response":before[code]},"response")-_media_types({"response":after[code]},"response")
            if lost:response_media[(*key,code)]=tuple(sorted(lost))
    return {**contract_report(previous,current),"removed_parameters":removed_params,"parameter_type_changes":type_changes,"removed_request_media":request_media,"removed_response_media":response_media}

def require_extended_compatibility(previous,current,**options):
    report=extended_contract_report(previous,current,**options)
    if breaking_candidates(report) or any(report[k] for k in ("removed_parameters","parameter_type_changes","removed_request_media","removed_response_media")):raise ValueError("Potential breaking API changes")
    return report
