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
