from sqlalchemy import inspect
from sqlalchemy.types import TypeEngine
from collections.abc import Mapping

def _types(db,table,expected,schema):
    if not isinstance(table,str) or not table or not isinstance(expected,Mapping) or len(expected)>1000:raise ValueError("Invalid column type contract")
    for name,kind in expected.items():
        kinds=kind if isinstance(kind,tuple) else (kind,)
        if not isinstance(name,str) or not name or not 1<=len(kinds)<=16 or any(not isinstance(k,type) or not issubclass(k,TypeEngine) for k in kinds):raise TypeError("Expected SQLAlchemy type class")
    return {row["name"]:row["type"] for row in inspect(db.engine).get_columns(table,schema=schema)}

def column_type_mismatches(db,table,expected,*,schema=None):
    types=_types(db,table,expected,schema)
    return {name:{"expected":[k.__name__ for k in (kind if isinstance(kind,tuple) else (kind,))],"actual":str(types[name]) if name in types else None} for name,kind in expected.items() if name not in types or not isinstance(types[name],kind)}

def verify_column_types(db,table,expected,*,schema=None):
    types=_types(db,table,expected,schema)
    for name,kind in expected.items():
        if name not in types or not isinstance(types[name],kind):raise ValueError("Column type mismatch: "+name)
    return {name:str(types[name]) for name in expected}

def column_type_inventory(db,table,*,schema=None):
    return {k:str(v) for k,v in _types(db,table,{},schema).items()}

def column_type_names(db,table,*,schema=None):
    return {k:type(v).__name__ for k,v in _types(db,table,{},schema).items()}

def columns_of_type(db,table,kind,*,schema=None):
    if not isinstance(kind,type) or not issubclass(kind,TypeEngine): raise TypeError('Expected SQLAlchemy type')
    return tuple(k for k,v in _types(db,table,{},schema).items() if isinstance(v,kind))

def column_type_report(db,table,expected,*,schema=None):
    errors=column_type_mismatches(db,table,expected,schema=schema)
    return {'inventory':column_type_inventory(db,table,schema=schema),'mismatches':errors,'valid':not errors}

def column_types_ready(db,table,expected,*,schema=None):
    return not column_type_mismatches(db,table,expected,schema=schema)

def column_type_changes(previous,current):
    if not isinstance(previous,Mapping) or not isinstance(current,Mapping): raise ValueError('Expected inventories')
    return {k:{'before':previous.get(k),'after':current.get(k)} for k in sorted(previous.keys()|current.keys()) if k not in previous or k not in current or previous[k]!=current[k]}

def column_type_batch(db,tables,*,schema=None):
    if not isinstance(tables,(list,tuple)) or len(tables)>100 or any(not isinstance(t,str) or not t for t in tables) or len(set(tables))!=len(tables): raise ValueError('Invalid tables')
    return {t:column_type_inventory(db,t,schema=schema) for t in tables}

def column_type_batch_report(db,requirements,*,schema=None):
    if not isinstance(requirements,Mapping) or len(requirements)>100: raise ValueError('Invalid requirements')
    return {k:column_type_report(db,k,v,schema=schema) for k,v in requirements.items()}

def require_column_type_batch(db,requirements,*,schema=None):
    report=column_type_batch_report(db,requirements,schema=schema)
    if any(not v['valid'] for v in report.values()): raise ValueError('Column type contract failed')
    return report

def column_string_lengths(db,table,*,schema=None):
    from sqlalchemy import String
    return {k:v.length for k,v in _types(db,table,{},schema).items() if isinstance(v,String)}
