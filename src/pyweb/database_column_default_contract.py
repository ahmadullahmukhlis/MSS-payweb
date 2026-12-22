from sqlalchemy import inspect
from collections.abc import Mapping

def default_mismatches(db,table,expected,*,schema=None,exact=False):
    if not isinstance(table,str) or not 1<=len(table)<=256 or not isinstance(expected,Mapping) or len(expected)>1000 or type(exact) is not bool or any(not isinstance(k,str) or not k or (v is not None and not isinstance(v,str)) for k,v in expected.items()):raise ValueError("Invalid default contract")
    columns={row["name"]:row.get("default") for row in inspect(db.engine).get_columns(table,schema=schema)}
    result={name:{"expected":value,"actual":columns.get(name),"missing":name not in columns} for name,value in expected.items() if name not in columns or columns[name]!=value}
    if exact:
        for name in sorted(columns.keys()-expected.keys()):result[name]={"expected":None,"actual":columns[name],"unexpected":True}
    return result

def verify_defaults(db,table,expected,*,schema=None):
    if default_mismatches(db,table,expected,schema=schema):raise ValueError("Server default mismatch")
    return dict(expected)


def default_inventory(db,table,*,schema=None):
    return {v['name']:v.get('default') for v in inspect(db.engine).get_columns(table,schema=schema)}


def default_columns(inventory):
    return tuple(sorted(k for k,v in inventory.items() if v is not None))


def defaultless_columns(inventory):
    return tuple(sorted(k for k,v in inventory.items() if v is None))


def default_changes(before,after):
    return {k:{'before':before.get(k),'after':after.get(k),'added':k not in before,'removed':k not in after} for k in sorted(before.keys()|after.keys()) if k not in before or k not in after or before[k]!=after[k]}


def default_report(db,table,expected,*,schema=None,exact=False):
    rows=default_inventory(db,table,schema=schema);errors=default_mismatches(db,table,expected,schema=schema,exact=exact)
    return {'ready':not errors,'defaults':default_columns(rows),'mismatches':errors}


def default_batch_audit(db,requirements,*,schema=None):
    if not isinstance(requirements,Mapping) or len(requirements)>100: raise ValueError('Invalid table contracts')
    return {k:default_report(db,k,v,schema=schema) for k,v in requirements.items()}


def require_default_batch(db,requirements,*,schema=None):
    rows=default_batch_audit(db,requirements,schema=schema)
    if any(not v['ready'] for v in rows.values()): raise RuntimeError('Default contract failed')
    return rows


def default_required_columns(db,table,names,*,schema=None):
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(k,str) for k in names): raise ValueError('Invalid columns')
    rows=default_inventory(db,table,schema=schema)
    if any(k not in rows or rows[k] is None for k in names): raise ValueError('Missing defaults')
    return {k:rows[k] for k in names}


def default_forbidden_columns(db,table,names,*,schema=None):
    if not isinstance(names,(tuple,list)) or len(names)>1000: raise ValueError('Invalid columns')
    rows=default_inventory(db,table,schema=schema)
    if any(k not in rows or rows[k] is not None for k in names): raise ValueError('Unexpected defaults')
    return True


def default_release_gate(db,requirements,*,schema=None):
    def check():
        return all(v['ready'] for v in default_batch_audit(db,requirements,schema=schema).values())
    return check

def validate_default_inventory(inventory):
    if not isinstance(inventory,Mapping) or len(inventory)>1000 or any(not isinstance(k,str) or not k or (v is not None and not isinstance(v,str)) for k,v in inventory.items()): raise ValueError('Invalid inventory')
    return dict(inventory)

def default_inventory_counts(inventory):
    rows=validate_default_inventory(inventory)
    return {'total':len(rows),'defaulted':len(default_columns(rows)),'defaultless':len(defaultless_columns(rows))}

def default_select(inventory,names):
    rows=validate_default_inventory(inventory)
    if not isinstance(names,(list,tuple)) or len(names)>1000 or any(not isinstance(k,str) or k not in rows for k in names): raise ValueError('Unknown column')
    return {k:rows[k] for k in names}

def default_matching_columns(inventory,value):
    if value is not None and not isinstance(value,str): raise ValueError('Invalid default')
    return tuple(sorted(k for k,v in validate_default_inventory(inventory).items() if v==value))

def default_inventory_compare(inventory,expected,*,exact=False):
    actual,wanted=map(validate_default_inventory,(inventory,expected))
    if type(exact) is not bool: raise ValueError('Invalid policy')
    return {k:{'expected':wanted.get(k),'actual':actual.get(k),'missing':k not in actual,'unexpected':k not in wanted} for k in sorted((actual.keys()|wanted.keys()) if exact else wanted.keys()) if k not in actual or k not in wanted or actual[k]!=wanted[k]}

def default_inventory_ready(inventory,expected,*,exact=False):
    return not default_inventory_compare(inventory,expected,exact=exact)

def default_inventory_document(inventory):
    return [{'column':k,'default':v} for k,v in sorted(validate_default_inventory(inventory).items())]

def default_inventory_from_document(document):
    if not isinstance(document,(list,tuple)) or len(document)>1000: raise ValueError('Invalid document')
    result={}
    for row in document:
        if not isinstance(row,dict) or set(row)!={'column','default'} or not isinstance(row['column'],str) or row['column'] in result: raise ValueError('Invalid row')
        result[row['column']]=row['default']
    return validate_default_inventory(result)

def default_require_inventory(inventory,expected,*,exact=False):
    if not default_inventory_ready(inventory,expected,exact=exact): raise ValueError('Default mismatch')
    return validate_default_inventory(inventory)

def default_change_summary(before,after):
    changes=default_changes(*map(validate_default_inventory,(before,after)))
    return {'added':tuple(k for k,v in changes.items() if v['added']),'removed':tuple(k for k,v in changes.items() if v['removed']),'changed':tuple(k for k,v in changes.items() if not v['added'] and not v['removed'])}

def default_snapshot(tables,*,schema=None):
    if not isinstance(tables,Mapping) or not 1<=len(tables)<=100 or any(not isinstance(k,str) or not k for k in tables):raise ValueError("Invalid table inventory")
    if schema is not None and (not isinstance(schema,str) or not schema):raise ValueError("Invalid schema")
    return {"schema":schema,"tables":{k:validate_default_inventory(v) for k,v in tables.items()}}

def default_snapshot_capture(db,tables,*,schema=None):
    if not isinstance(tables,(tuple,list)) or not 1<=len(tables)<=100 or len(set(tables))!=len(tables):raise ValueError("Invalid table selection")
    return default_snapshot({k:default_inventory(db,k,schema=schema) for k in tables},schema=schema)

def default_snapshot_json(snapshot):
    import json
    row=default_snapshot(**snapshot)
    return json.dumps(row,sort_keys=True,separators=(",",":"),ensure_ascii=False)

def default_snapshot_digest(snapshot):
    import hashlib
    return hashlib.sha256(default_snapshot_json(snapshot).encode()).hexdigest()

def default_snapshot_load(raw,*,maximum=1048576):
    import json
    if type(maximum) is not int or not 1<=maximum<=16777216 or not isinstance(raw,str) or len(raw.encode())>maximum:raise ValueError("Invalid snapshot")
    def unique(pairs):
        result={}
        for k,v in pairs:
            if k in result:raise ValueError("Duplicate key")
            result[k]=v
        return result
    row=json.loads(raw,object_pairs_hook=unique)
    if not isinstance(row,dict) or set(row)!={"schema","tables"}:raise ValueError("Invalid snapshot")
    return default_snapshot(**row)

def default_snapshot_diff(previous,current):
    a,b=map(lambda r:default_snapshot(**r),(previous,current))
    if a["schema"]!=b["schema"]:raise ValueError("Schema mismatch")
    x,y=a["tables"],b["tables"]
    return {"added":tuple(sorted(y.keys()-x.keys())),"removed":tuple(sorted(x.keys()-y.keys())),"changed":{k:default_change_summary(x[k],y[k]) for k in sorted(x.keys()&y.keys()) if x[k]!=y[k]}}

def default_snapshot_require(previous,current):
    report=default_snapshot_diff(previous,current)
    if any(report.values()):raise RuntimeError("Server default drift")
    return current

def default_snapshot_verify(db,snapshot):
    row=default_snapshot(**snapshot)
    return default_snapshot_require(row,default_snapshot_capture(db,list(row["tables"]),schema=row["schema"]))

def default_snapshot_summary(snapshot):
    row=default_snapshot(**snapshot);counts=[default_inventory_counts(v) for v in row["tables"].values()]
    return {"tables":len(counts),"columns":sum(v["total"] for v in counts),"defaulted":sum(v["defaulted"] for v in counts),"sha256":default_snapshot_digest(row)}

def default_snapshot_select(snapshot,tables):
    row=default_snapshot(**snapshot)
    if not isinstance(tables,(list,tuple)) or not tables or len(set(tables))!=len(tables) or not set(tables)<=row["tables"].keys():raise ValueError("Invalid selection")
    return default_snapshot({k:row["tables"][k] for k in tables},schema=row["schema"])
