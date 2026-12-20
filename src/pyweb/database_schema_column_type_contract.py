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
