from sqlalchemy import inspect
from itertools import islice

def require_views(db,names,*,schema=None,maximum=1000,exact=False):
    if type(maximum) is not int or not 1<=maximum<=10000 or type(exact) is not bool:
        raise ValueError("Invalid view policy")
    def valid(v):
        return isinstance(v,str) and 1<=len(v)<=256 and bool(v.strip()) and v.isprintable()
    if schema is not None and not valid(schema):
        raise ValueError("Invalid schema name")
    if isinstance(names,(str,bytes)):
        raise ValueError("Expected view inventory")
    try: rows=list(islice(names,maximum+1))
    except TypeError as exc: raise ValueError("Expected view inventory") from exc
    if not 1<=len(rows)<=maximum or any(not valid(v) for v in rows):
        raise ValueError("View names required")
    required=set(rows)
    available=set(inspect(db.engine).get_view_names(schema=schema))
    if not required<=available:raise ValueError("Required database views missing")
    if exact and required!=available:raise ValueError("Unexpected database views")
    return sorted(required)
