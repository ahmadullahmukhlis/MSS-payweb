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
