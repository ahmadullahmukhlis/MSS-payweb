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
