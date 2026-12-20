from sqlalchemy import inspect
from itertools import islice
from collections.abc import Mapping

def check_primary_keys(db,requirements,*,schema=None,max_tables=1000,max_columns=128,ordered=True):
    def valid(v):
        return isinstance(v,str) and 1<=len(v)<=256 and bool(v.strip()) and v.isprintable()
    if type(ordered) is not bool or any(type(v) is not int or not 1<=v<=10000 for v in (max_tables,max_columns)):
        raise ValueError("Invalid primary key budget")
    if schema is not None and not valid(schema):
        raise ValueError("Invalid schema name")
    if not isinstance(requirements,Mapping) or len(requirements)>max_tables:
        raise ValueError("Invalid primary key inventory")
    prepared={}
    for table,columns in requirements.items():
        if not valid(table) or isinstance(columns,(str,bytes)):
            raise ValueError("Invalid primary key contract")
        try: expected=list(islice(columns,max_columns+1))
        except TypeError as exc: raise ValueError("Invalid primary key columns") from exc
        if not 1<=len(expected)<=max_columns or any(not valid(c) for c in expected) or len(set(expected))!=len(expected):
            raise ValueError("Invalid primary key contract")
        prepared[table]=expected
    inspector=inspect(db.engine)
    problems={}
    for table,expected in prepared.items():
        if not inspector.has_table(table,schema=schema):
            problems[table]={"expected":expected,"actual":None}
            continue
        actual=inspector.get_pk_constraint(table,schema=schema).get("constrained_columns") or []
        if (actual!=expected if ordered else set(actual)!=set(expected)):problems[table]={"expected":expected,"actual":actual}
    return problems

def primary_key_inventory(db,tables,*,schema=None):
    if not isinstance(tables,(list,tuple)) or len(tables)>100 or any(not isinstance(t,str) or not t for t in tables) or len(set(tables))!=len(tables):raise ValueError("Invalid table selection")
    inspector=inspect(db.engine)
    return {t:tuple(inspector.get_pk_constraint(t,schema=schema).get("constrained_columns") or ()) if inspector.has_table(t,schema=schema) else None for t in tables}

def single_key_tables(inventory):
    return tuple(sorted(t for t,cols in inventory.items() if cols is not None and len(cols)==1))

def composite_key_tables(inventory):
    return tuple(sorted(t for t,cols in inventory.items() if cols is not None and len(cols)>1))

def keyless_tables(inventory):
    return tuple(sorted(t for t,cols in inventory.items() if cols is not None and not cols))

def missing_tables(inventory):
    return tuple(sorted(t for t,cols in inventory.items() if cols is None))

def key_columns(inventory,table):
    cols=inventory[table]
    if cols is None:raise LookupError("Table missing")
    return tuple(cols)

def require_primary_keys(db,requirements,*,schema=None):
    if check_primary_keys(db,requirements,schema=schema):raise RuntimeError("Primary key contract mismatch")
    return True

def primary_key_changes(previous,current):
    return {t:{"before":previous.get(t),"after":current.get(t)} for t in sorted(previous.keys()|current.keys()) if previous.get(t)!=current.get(t) or (t in previous)!=(t in current)}

def primary_key_summary(inventory):
    return {"single":single_key_tables(inventory),"composite":composite_key_tables(inventory),"keyless":keyless_tables(inventory),"missing":missing_tables(inventory)}

def primary_key_report(db,tables,*,schema=None):
    inventory=primary_key_inventory(db,tables,schema=schema)
    return {"inventory":inventory,"summary":primary_key_summary(inventory)}

