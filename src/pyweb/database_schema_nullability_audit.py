from sqlalchemy import inspect
from collections.abc import Mapping

def nullability_mismatches(db,table,expected,*,schema=None,exact=False):
    if not isinstance(table,str) or not 1<=len(table)<=256 or not isinstance(expected,Mapping) or len(expected)>1000 or type(exact) is not bool or any(not isinstance(k,str) or not k or type(v) is not bool for k,v in expected.items()):raise ValueError("Invalid nullability contract")
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    columns={c["name"]:c for c in inspector.get_columns(table,schema=schema)}
    result={name:{"expected":nullable,"actual":columns[name].get("nullable") if name in columns else None} for name,nullable in expected.items() if name not in columns or columns[name].get("nullable")!=nullable}
    if exact:
        for name in sorted(columns.keys()-expected.keys()):result[name]={"expected":None,"actual":columns[name].get("nullable")}
    return result

def column_nullability(db,table,*,schema=None):
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    return {c["name"]:c.get("nullable") for c in inspector.get_columns(table,schema=schema)}

def nullable_names(columns):
    return tuple(sorted(n for n,v in columns.items() if v is True))

def nonnull_names(columns):
    return tuple(sorted(n for n,v in columns.items() if v is False))

def unknown_nullability(columns):
    return tuple(sorted(n for n,v in columns.items() if type(v) is not bool))

def missing_columns(columns,expected):
    return tuple(sorted(set(expected)-set(columns)))

def nullability_changes(previous,current):
    return {n:{"before":previous[n],"after":current[n]} for n in sorted(previous.keys() & current.keys()) if previous[n] is not current[n]}

def nullability_summary(columns):
    return {"nullable":nullable_names(columns),"nonnull":nonnull_names(columns),"unknown":unknown_nullability(columns)}

def require_nullability(db,table,expected,*,schema=None):
    mismatches=nullability_mismatches(db,table,expected,schema=schema)
    if mismatches:raise ValueError("Schema nullability mismatch")
    return True

def nullability_report(db,table,*,schema=None):
    columns=column_nullability(db,table,schema=schema)
    return {"columns":columns,**nullability_summary(columns)}

def tightened_columns(previous,current):
    return tuple(sorted(n for n in previous.keys() & current.keys() if previous[n] is True and current[n] is False))
