from sqlalchemy import inspect
def require_views(db,names,*,schema=None):
    required=set(names)
    if not required or any(not isinstance(n,str) or not n for n in required):raise ValueError("View names required")
    available=set(inspect(db.engine).get_view_names(schema=schema))
    if not required<=available:raise ValueError("Required database views missing")
    return sorted(required)
