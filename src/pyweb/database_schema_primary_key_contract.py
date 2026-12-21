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

def validate_primary_key_inventory(inventory):
    if not isinstance(inventory,Mapping) or len(inventory)>1000: raise ValueError('Invalid inventory')
    result={}
    for table,columns in inventory.items():
        if not isinstance(table,str) or not table.strip(): raise ValueError('Invalid table')
        if columns is not None and (not isinstance(columns,(tuple,list)) or len(columns)>128 or any(not isinstance(c,str) or not c.strip() for c in columns) or len(set(columns))!=len(columns)): raise ValueError('Invalid columns')
        result[table]=None if columns is None else tuple(columns)
    return result

def primary_key_widths(inventory):
    return {k:len(v) if v is not None else None for k,v in validate_primary_key_inventory(inventory).items()}

def primary_key_counts(inventory):
    return {k:len(v) for k,v in primary_key_summary(validate_primary_key_inventory(inventory)).items()}

def tables_with_key_column(inventory,column):
    if not isinstance(column,str) or not column: raise ValueError('Invalid column')
    return tuple(sorted(k for k,v in validate_primary_key_inventory(inventory).items() if v is not None and column in v))

def require_keyed_inventory(inventory):
    inventory=validate_primary_key_inventory(inventory)
    if keyless_tables(inventory) or missing_tables(inventory): raise ValueError('Missing primary keys')
    return inventory

def require_single_key_inventory(inventory):
    inventory=require_keyed_inventory(inventory)
    if composite_key_tables(inventory): raise ValueError('Composite key not permitted')
    return inventory

def primary_key_inventory_document(inventory):
    return [{'table':k,'columns':None if v is None else list(v)} for k,v in sorted(validate_primary_key_inventory(inventory).items())]

def primary_key_inventory_from_document(document):
    if not isinstance(document,(tuple,list)) or len(document)>1000: raise ValueError('Invalid document')
    result={}
    for row in document:
        if not isinstance(row,dict) or set(row)!={'table','columns'} or not isinstance(row['table'],str) or row['table'] in result: raise ValueError('Invalid row')
        result[row['table']]=row['columns']
    return validate_primary_key_inventory(result)

def primary_key_contract_report(inventory,expected,*,ordered=True):
    actual=validate_primary_key_inventory(inventory);expected=require_keyed_inventory(expected)
    if type(ordered) is not bool: raise ValueError('Invalid ordering policy')
    return {k:{'expected':v,'actual':actual.get(k)} for k,v in expected.items() if actual.get(k) is None or (actual[k]!=v if ordered else set(actual[k])!=set(v))}

def primary_key_contract_ready(inventory,expected,*,ordered=True):
    return not primary_key_contract_report(inventory,expected,ordered=ordered)
