"""Compare explicit public Settings fields without inspecting the database URL."""
from dataclasses import dataclass
from .config import Settings

PUBLIC_FIELDS=("name","environment","debug","cors_origins")

@dataclass(frozen=True)
class ConfigDrift:
    changed: tuple
    unchanged: tuple
    critical: tuple

    @property
    def ready(self):
        return not self.critical

def public_drift(expected,actual,*,fields=PUBLIC_FIELDS,critical=("environment","debug")):
    if not isinstance(expected,Settings) or not isinstance(actual,Settings):
        raise TypeError("Expected Settings")
    if not isinstance(fields,(tuple,list)) or not isinstance(critical,(tuple,list)):
        raise TypeError("Expected field sequences")
    if len(fields)>len(PUBLIC_FIELDS) or len(critical)>len(PUBLIC_FIELDS) or len(set(fields))!=len(fields) or not set(fields)<=set(PUBLIC_FIELDS) or not set(critical)<=set(fields):
        raise ValueError("Invalid public field policy")
    changed=[]
    unchanged=[]
    for field in fields:
        left,right=getattr(expected,field),getattr(actual,field)
        if field=="cors_origins":
            left,right=frozenset(left),frozenset(right)
        (changed if left!=right else unchanged).append(field)
    return ConfigDrift(tuple(changed),tuple(unchanged),tuple(f for f in changed if f in critical))


def drift_document(drift):
    if not isinstance(drift,ConfigDrift):raise TypeError('Expected drift')
    return {'changed':list(drift.changed),'unchanged':list(drift.unchanged),'critical':list(drift.critical)}


def drift_from_document(row):
    if not isinstance(row,dict) or set(row)!={'changed','unchanged','critical'} or any(not isinstance(v,(list,tuple)) or len(v)>len(PUBLIC_FIELDS) or any(k not in PUBLIC_FIELDS for k in v) or len(set(v))!=len(v) for v in row.values()):raise ValueError('Invalid drift document')
    a,b,c=(tuple(row[k]) for k in ('changed','unchanged','critical'))
    if set(a)&set(b) or not set(c)<=set(a):raise ValueError('Inconsistent drift')
    return ConfigDrift(a,b,c)


def drift_require_ready(drift):
    row=drift_from_document(drift_document(drift))
    if not row.ready:raise RuntimeError('Critical configuration drift')
    return row


def drift_json(drift):
    import json
    return json.dumps(drift_document(drift_from_document(drift_document(drift))),sort_keys=True)


def drift_fleet(expected,deployments,**options):
    if not isinstance(deployments,dict) or len(deployments)>1000 or any(not isinstance(k,str) or not k for k in deployments):raise ValueError('Invalid deployment inventory')
    return {k:public_drift(expected,v,**options) for k,v in deployments.items()}


def drift_fleet_report(expected,deployments,**options):
    rows=drift_fleet(expected,deployments,**options)
    return {'ready':all(v.ready for v in rows.values()),'unready':tuple(k for k,v in rows.items() if not v.ready),'deployments':{k:drift_document(v) for k,v in rows.items()}}


def drift_fleet_gate(expected,deployments,**options):
    row=drift_fleet_report(expected,deployments,**options)
    if not row['ready']:raise RuntimeError('Deployment configuration mismatch')
    return row


def drift_field_counts(expected,deployments,**options):
    from collections import Counter
    return dict(Counter(k for v in drift_fleet(expected,deployments,**options).values() for k in v.changed))


def drift_public_gate(expected,actual,**options):
    return drift_require_ready(public_drift(expected,actual,**options))


def drift_health_check(expected,load,**options):
    from .orm_tools import sync_call
    if not callable(load):raise TypeError('Expected settings loader')
    def check():
        return public_drift(expected,sync_call(load),**options).ready
    return check

def drift_inventory(reports):
    if not isinstance(reports,dict) or not 1<=len(reports)<=1000 or any(not isinstance(k,str) or not k for k in reports): raise ValueError('Invalid inventory')
    return {k:drift_from_document(drift_document(v)) for k,v in reports.items()}

def drift_critical_inventory(reports):
    return {k:v.critical for k,v in drift_inventory(reports).items() if v.critical}

def drift_changed_inventory(reports):
    return {k:v.changed for k,v in drift_inventory(reports).items() if v.changed}

def drift_require_budget(reports,*,maximum_changed):
    if type(maximum_changed) is not int or maximum_changed<0: raise ValueError('Invalid budget')
    rows=drift_inventory(reports)
    if any(not v.ready for v in rows.values()) or sum(len(v.changed) for v in rows.values())>maximum_changed: raise RuntimeError('Configuration drift budget exceeded')
    return rows

def drift_inventory_digest(reports):
    import hashlib,json
    rows={k:drift_document(v) for k,v in drift_inventory(reports).items()}
    return hashlib.sha256(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def drift_inventory_require_digest(reports,expected):
    import hmac,re
    if not isinstance(expected,str) or not re.fullmatch(r'[a-f0-9]{64}',expected) or not hmac.compare_digest(drift_inventory_digest(reports),expected): raise ValueError('Drift inventory mismatch')
    return drift_inventory(reports)

def drift_inventory_transitions(before,after):
    a,b=map(drift_inventory,(before,after));common=a.keys()&b.keys()
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'regressed':tuple(sorted(k for k in common if a[k].ready and not b[k].ready)),'recovered':tuple(sorted(k for k in common if not a[k].ready and b[k].ready))}

def drift_require_quorum(reports,minimum):
    rows=drift_inventory(reports)
    if type(minimum) is not int or not 1<=minimum<=len(rows): raise ValueError('Invalid quorum')
    ready=tuple(sorted(k for k,v in rows.items() if v.ready))
    if len(ready)<minimum: raise RuntimeError('Deployment quorum unavailable')
    return ready

def drift_inventory_summary(reports):
    rows=drift_inventory(reports)
    return {'deployments':len(rows),'ready':sum(v.ready for v in rows.values()),'changed_fields':sum(len(v.changed) for v in rows.values()),'critical_fields':sum(len(v.critical) for v in rows.values())}

def drift_inventory_documents(reports):
    return {k:drift_document(v) for k,v in drift_inventory(reports).items()}
