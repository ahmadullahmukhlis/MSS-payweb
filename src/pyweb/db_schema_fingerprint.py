import hashlib
import json
from sqlalchemy import inspect

def schema_snapshot(engine,*,tables,schema=None):
    if isinstance(tables,str):raise TypeError("Expected table names")
    names=sorted(set(tables))
    if not names or len(names)>1000:raise ValueError("Invalid table list")
    inspector=inspect(engine)
    result={}
    for name in names:
        columns=inspector.get_columns(name,schema=schema)
        pk=inspector.get_pk_constraint(name,schema=schema)
        result[name]={"columns":sorted([{"name":c["name"],"type":str(c["type"]),"nullable":bool(c["nullable"])} for c in columns],key=lambda c:c["name"]),"primary_key":pk.get("constrained_columns") or []}
    return result

def fingerprint(snapshot):
    return hashlib.sha256(json.dumps(snapshot,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()

def changed_tables(before,after):
    return sorted(k for k in before.keys()|after.keys() if before.get(k)!=after.get(k))
