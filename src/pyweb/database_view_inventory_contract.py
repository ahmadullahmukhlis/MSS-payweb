from sqlalchemy import inspect
from itertools import islice

def view_inventory(db,names,*,schema=None):
    if isinstance(names,(str,bytes)):raise ValueError("View names required")
    raw=tuple(islice(names,1001))
    if not 1<=len(raw)<=1000 or any(not isinstance(n,str) or not 1<=len(n)<=256 for n in raw):raise ValueError("View names required")
    required=set(raw)
    available=set(inspect(db.engine).get_view_names(schema=schema))
    return {"present":sorted(required&available),"missing":sorted(required-available),"extra":sorted(available-required)}

def require_views(db,names,*,schema=None,exact=False):
    if type(exact) is not bool:raise ValueError("Invalid view policy")
    result=view_inventory(db,names,schema=schema)
    if result["missing"] or (exact and result["extra"]):raise ValueError("Required database views missing or unexpected")
    return result["present"]
