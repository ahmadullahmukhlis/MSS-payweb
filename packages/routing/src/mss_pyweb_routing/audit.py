from pyweb.core import Router

def audit_routes(router,*,maximum=1000):
    """Report exact duplicate names and method/path pairs on an explicit Router."""
    if not isinstance(router,Router):raise TypeError("Router required")
    if type(maximum) is not int or not 1<=maximum<=10000:raise ValueError("Invalid route budget")
    if len(router.routes)>maximum:raise ValueError("Route budget exceeded")
    from collections import Counter
    rows=router.route_catalog()
    names=Counter(row["name"] for row in rows if row["name"])
    pairs=Counter((method,row["path"]) for row in rows for method in row["methods"])
    duplicates=sorted(name for name,count in names.items() if count>1)
    conflicts=[{"method":method,"path":path} for (method,path),count in sorted(pairs.items()) if count>1]
    return {"ready":not duplicates and not conflicts,"routes":len(rows),"duplicate_names":duplicates,"conflicts":conflicts}
