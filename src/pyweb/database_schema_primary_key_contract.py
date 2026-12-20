from sqlalchemy import inspect
from itertools import islice
from collections.abc import Mapping

def check_primary_keys(db,requirements,*,schema=None,max_tables=1000,max_columns=128):
    def valid(v):
        return isinstance(v,str) and 1<=len(v)<=256 and bool(v.strip()) and v.isprintable()
    if any(type(v) is not int or not 1<=v<=10000 for v in (max_tables,max_columns)):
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
        if actual!=expected:problems[table]={"expected":expected,"actual":actual}
    return problems
