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
