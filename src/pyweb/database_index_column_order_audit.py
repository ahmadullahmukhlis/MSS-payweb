from sqlalchemy import inspect
from itertools import islice

def missing_indexes(db,table,required,*,schema=None,unique_only=False):
    if not isinstance(table,str) or not table or isinstance(required,(str,bytes)) or type(unique_only) is not bool:raise ValueError("Invalid index contract")
    raw=tuple(islice(required,1001))
    if len(raw)>1000:raise ValueError("Too many indexes")
    expected=set()
    for columns in raw:
        if isinstance(columns,(str,bytes)):raise ValueError("Invalid index contract")
        names=tuple(islice(columns,101))
        if not 1<=len(names)<=100 or any(not isinstance(c,str) or not c for c in names) or len(set(names))!=len(names):raise ValueError("Invalid index contract")
        expected.add(names)
    found={tuple(row.get("column_names") or ()) for row in inspect(db.engine).get_indexes(table,schema=schema) if not unique_only or row.get("unique")}
    return sorted(expected-found)
