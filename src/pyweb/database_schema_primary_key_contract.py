from sqlalchemy import inspect
from collections.abc import Mapping
from itertools import islice

def check_primary_keys(db,requirements,*,schema=None,ordered=True):
    if not isinstance(requirements,Mapping) or len(requirements)>1000 or type(ordered) is not bool:raise ValueError("Invalid primary key contract")
    validated={}
    for table,columns in requirements.items():
        if not isinstance(table,str) or not 1<=len(table)<=256 or isinstance(columns,(str,bytes)):raise ValueError("Invalid primary key contract")
        expected=list(islice(columns,101))
        if not 1<=len(expected)<=100 or any(not isinstance(n,str) or not n for n in expected) or len(set(expected))!=len(expected):raise ValueError("Invalid primary key contract")
        validated[table]=expected
    inspector=inspect(db.engine)
    problems={}
    for table,expected in validated.items():
        if not inspector.has_table(table,schema=schema):
            problems[table]={"expected":expected,"actual":None}
            continue
        actual=inspector.get_pk_constraint(table,schema=schema).get("constrained_columns") or []
        if (actual!=expected if ordered else set(actual)!=set(expected)):problems[table]={"expected":expected,"actual":actual}
    return problems
