from .core import ServiceProvider
class RequiredBindings(ServiceProvider):
    def __init__(self,*keys):
        self.keys=tuple(keys)
        if not self.keys or len(set(self.keys))!=len(self.keys):raise ValueError("Unique binding keys required")
    def boot(self,app):
        container=app.container
        with container._lock:
            if any(key not in container._bindings and key not in container._instances for key in self.keys):raise RuntimeError("Required service binding missing")

def validate_contract(contract):
    if not isinstance(contract,dict) or not 1<=len(contract)<=100:raise ValueError("Invalid binding contract")
    result={}
    for key,kinds in contract.items():
        if not isinstance(key,str) or not 1<=len(key)<=128 or not isinstance(kinds,(tuple,list)) or not kinds or any(k not in ("instance","singleton","scoped","transient") for k in kinds) or len(set(kinds))!=len(kinds):raise ValueError("Invalid binding requirement")
        result[key]=tuple(kinds)
    return result

def binding_snapshot(container,contract):
    contract=validate_contract(contract)
    with container._lock:
        return {key:container.lifetime(key) if container.bound(key) else None for key in contract}

def binding_report(container,contract):
    contract=validate_contract(contract);snapshot=binding_snapshot(container,contract)
    missing=tuple(k for k,v in snapshot.items() if v is None)
    mismatched=tuple(k for k,v in snapshot.items() if v is not None and v not in contract[k])
    return {"ready":not missing and not mismatched,"missing":missing,"mismatched":mismatched,"lifetimes":snapshot}

def require_binding_contract(container,contract):
    report=binding_report(container,contract)
    if not report["ready"]:raise RuntimeError("Service binding contract failed")
    return report

def merge_binding_contracts(*contracts):
    if not 1<=len(contracts)<=20:raise ValueError("Invalid contracts")
    result={}
    for contract in contracts:
        for key,kinds in validate_contract(contract).items():
            result[key]=tuple(sorted(set(result.get(key,kinds))&set(kinds)))
            if not result[key]:raise ValueError("Conflicting binding requirements")
    return validate_contract(result)

def binding_changes(previous,current,contract):
    a,b=(binding_snapshot(c,contract) for c in (previous,current))
    return {k:(a[k],b[k]) for k in a if a[k]!=b[k]}

def lifetime_counts(report):
    from collections import Counter
    return dict(Counter(v if v is not None else "missing" for v in report["lifetimes"].values()))

class RequiredLifetimes(ServiceProvider):
    def __init__(self,contract):self.contract=validate_contract(contract)
    def boot(self,app):require_binding_contract(app.container,self.contract)

def select_contract(contract,keys):
    contract=validate_contract(contract)
    if not isinstance(keys,(tuple,list)) or not keys or len(set(keys))!=len(keys) or any(k not in contract for k in keys):raise ValueError("Invalid binding selection")
    return {k:contract[k] for k in keys}

def binding_fleet_report(containers,contract):
    contract=validate_contract(contract)
    if not isinstance(containers,dict) or not 1<=len(containers)<=50 or any(not isinstance(n,str) or not n for n in containers):raise ValueError("Invalid container selection")
    reports={n:binding_report(c,contract) for n,c in containers.items()}
    return {"ready":all(r["ready"] for r in reports.values()),"containers":reports}

def binding_required_keys(contract):
    return tuple(validate_contract(contract))

def binding_allowed_lifetimes(contract,key):
    return validate_contract(contract)[key]

def binding_missing_keys(container,contract):
    return binding_report(container,contract)['missing']

def binding_mismatched_keys(container,contract):
    return binding_report(container,contract)['mismatched']

def binding_ready_keys(container,contract):
    r=binding_report(container,contract)
    return tuple(k for k in r['lifetimes'] if k not in r['missing'] and k not in r['mismatched'])

def binding_coverage(container,contract):
    from fractions import Fraction
    rows=validate_contract(contract)
    return Fraction(len(binding_ready_keys(container,rows)),len(rows))

def binding_contract_diff(previous,current):
    a,b=map(validate_contract,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if set(a[k])!=set(b[k])))}

def binding_contract_digest(contract):
    import hashlib,json
    rows={k:sorted(v) for k,v in validate_contract(contract).items()}
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def binding_fleet_failures(containers,contract):
    report=binding_fleet_report(containers,contract)
    return tuple(k for k,v in report['containers'].items() if not v['ready'])

def require_binding_fleet(containers,contract):
    report=binding_fleet_report(containers,contract)
    if not report['ready']: raise RuntimeError('Fleet binding contract failed')
    return report
