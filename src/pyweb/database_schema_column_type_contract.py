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

def column_shape_inventory(db,table,*,schema=None):
    rows=inspect(db.engine).get_columns(table,schema=schema)
    return {r["name"]:{"type":type(r["type"]).__name__,"length":getattr(r["type"],"length",None),"precision":getattr(r["type"],"precision",None),"scale":getattr(r["type"],"scale",None),"nullable":bool(r["nullable"])} for r in rows}

def column_shape_requirements(requirements):
    if not isinstance(requirements,Mapping) or not 1<=len(requirements)<=1000: raise ValueError("Invalid shape requirements")
    for name,fields in requirements.items():
        if not isinstance(name,str) or not name or not isinstance(fields,Mapping) or not fields or not fields.keys()<={"type","length","precision","scale","nullable"}: raise ValueError("Invalid field requirements")
        for k,v in fields.items():
            if k=="type" and (not isinstance(v,str) or not v) or k=="nullable" and type(v) is not bool or k in ("length","precision","scale") and v is not None and (type(v) is not int or v<0): raise ValueError("Invalid column property")
    return {k:dict(v) for k,v in requirements.items()}

def column_shape_mismatches(db,table,requirements,*,schema=None):
    requirements=column_shape_requirements(requirements);actual=column_shape_inventory(db,table,schema=schema)
    return {name:{"expected":expected,"actual":actual.get(name)} for name,expected in requirements.items() if name not in actual or any(actual[name][k]!=v for k,v in expected.items())}

def require_column_shapes(db,table,requirements,*,schema=None):
    errors=column_shape_mismatches(db,table,requirements,schema=schema)
    if errors: raise ValueError("Column shape contract failed")
    return True

def column_shape_diff(before,after):
    return {k:{"before":before.get(k),"after":after.get(k)} for k in sorted(before.keys()|after.keys()) if k not in before or k not in after or before[k]!=after[k]}

def column_shapes_batch(db,requirements,*,schema=None):
    if not isinstance(requirements,Mapping) or not 1<=len(requirements)<=100: raise ValueError("Invalid table requirements")
    return {t:column_shape_mismatches(db,t,v,schema=schema) for t,v in requirements.items()}

def require_column_shape_batch(db,requirements,*,schema=None):
    rows=column_shapes_batch(db,requirements,schema=schema)
    if any(rows.values()): raise ValueError("Column shape contract failed")
    return rows

def column_numeric_scales(db,table,*,schema=None):
    from sqlalchemy import Numeric
    return {k:{"precision":v.precision,"scale":v.scale} for k,v in _types(db,table,{},schema).items() if isinstance(v,Numeric)}

def column_nullable_fields(db,table,*,schema=None):
    return tuple(k for k,v in column_shape_inventory(db,table,schema=schema).items() if v["nullable"])

def column_shape_report(db,table,requirements,*,schema=None):
    errors=column_shape_mismatches(db,table,requirements,schema=schema)
    return {"table":table,"valid":not errors,"mismatches":errors}
