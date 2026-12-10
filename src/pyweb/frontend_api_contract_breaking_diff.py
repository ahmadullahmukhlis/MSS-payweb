def removed_operations(previous,current):
    methods=frozenset(("get","post","put","patch","delete","head","options","trace"))
    def operations(schema):
        return {(path,method):operation.get("operationId") for path,items in schema["paths"].items() for method,operation in items.items() if method in methods}
    old,new=operations(previous),operations(current)
    removed=sorted(old.keys()-new.keys())
    renamed=sorted(key for key in old.keys()&new.keys() if old[key]!=new[key])
    return {"removed":[{"path":p,"method":m} for p,m in removed],"renamed":[{"path":p,"method":m,"before":old[p,m],"after":new[p,m]} for p,m in renamed]}
