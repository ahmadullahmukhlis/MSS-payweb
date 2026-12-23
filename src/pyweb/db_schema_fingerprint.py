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

def schema_table_selection(tables):
    from itertools import islice
    if isinstance(tables,(str,bytes)):raise ValueError('Expected tables')
    rows=tuple(islice(tables,1001))
    if not 1<=len(rows)<=1000 or any(not isinstance(v,str) or not v or len(v)>256 for v in rows) or len(set(rows))!=len(rows):raise ValueError('Invalid tables')
    return tuple(sorted(rows))

def schema_column_contract(inspector,table,*,schema=None):
    return tuple({'name':c['name'],'type':str(c['type']),'nullable':c.get('nullable'),'default':None if c.get('default') is None else str(c['default'])} for c in inspector.get_columns(table,schema=schema))

def schema_index_contract(inspector,table,*,schema=None):
    return tuple(sorted(({'name':r['name'],'columns':tuple(r.get('column_names') or ()),'unique':bool(r.get('unique'))} for r in inspector.get_indexes(table,schema=schema)),key=lambda r:r['name'] or ''))

def schema_foreign_key_contract(inspector,table,*,schema=None):
    return tuple(sorted(({'local':tuple(r.get('constrained_columns') or ()),'target_schema':r.get('referred_schema'),'target':r['referred_table'],'remote':tuple(r.get('referred_columns') or ()),'ondelete':(r.get('options') or {}).get('ondelete'),'onupdate':(r.get('options') or {}).get('onupdate')} for r in inspector.get_foreign_keys(table,schema=schema)),key=lambda r:json.dumps(r,sort_keys=True)))

def schema_unique_contract(inspector,table,*,schema=None):
    return tuple(sorted(({'name':r.get('name'),'columns':tuple(r.get('column_names') or ())} for r in inspector.get_unique_constraints(table,schema=schema)),key=lambda r:json.dumps(r,sort_keys=True)))

def schema_detailed_snapshot(engine,*,tables,schema=None):
    names=schema_table_selection(tables);inspector=inspect(engine);result={}
    for table in names:
        if not inspector.has_table(table,schema=schema):raise LookupError('Table unavailable')
        result[table]={'columns':schema_column_contract(inspector,table,schema=schema),'primary_key':tuple(inspector.get_pk_constraint(table,schema=schema).get('constrained_columns') or ()),'indexes':schema_index_contract(inspector,table,schema=schema),'foreign_keys':schema_foreign_key_contract(inspector,table,schema=schema),'unique':schema_unique_contract(inspector,table,schema=schema)}
    return result

def schema_detailed_diff(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict):raise ValueError('Expected snapshots')
    return {'added':tuple(sorted(after.keys()-before.keys())),'removed':tuple(sorted(before.keys()-after.keys())),'changed':{k:tuple(sorted(field for field in before[k].keys()|after[k].keys() if before[k].get(field)!=after[k].get(field))) for k in sorted(before.keys()&after.keys()) if before[k]!=after[k]}}

def schema_table_fingerprints(snapshot):
    if not isinstance(snapshot,dict) or len(snapshot)>1000:raise ValueError('Invalid snapshot')
    return {k:fingerprint(v) for k,v in snapshot.items()}

def schema_require_snapshot(engine,expected,*,schema=None):
    if not isinstance(expected,dict):raise ValueError('Expected snapshot')
    actual=schema_detailed_snapshot(engine,tables=list(expected),schema=schema);diff=schema_detailed_diff(expected,actual)
    if any(diff.values()):raise RuntimeError('Database schema changed')
    return actual

def schema_snapshot_document(engine,*,tables,schema=None):
    snapshot=schema_detailed_snapshot(engine,tables=tables,schema=schema)
    return {'schema':schema,'tables':snapshot,'fingerprint':fingerprint(snapshot)}
