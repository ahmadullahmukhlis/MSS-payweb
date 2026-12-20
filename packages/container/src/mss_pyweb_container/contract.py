from pyweb.container import Container

def binding_contract(container,requirements):
    """Validate explicit lifetime expectations without resolving factories."""
    if not isinstance(container,Container):raise TypeError("Container required")
    if not isinstance(requirements,dict) or len(requirements)>100 or any(not isinstance(v,str) or v not in ("instance","transient","singleton","scoped") for v in requirements.values()):
        raise ValueError("Invalid dependency contract")
    catalog=container.catalog()
    missing=[];mismatches=[]
    for key,expected in requirements.items():
        if key not in catalog:missing.append(key)
        elif catalog[key]!=expected:mismatches.append({"key":key,"expected":expected,"actual":catalog[key]})
    return {"ready":not missing and not mismatches,"missing":missing,"mismatches":mismatches}
