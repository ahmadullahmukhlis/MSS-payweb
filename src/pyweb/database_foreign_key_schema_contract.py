from sqlalchemy import inspect
def missing_foreign_keys(db,table,required,*,schema=None):
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    expected={(tuple(local),target,tuple(remote)) for local,target,remote in required}
    if any(not local or not remote or len(local)!=len(remote) or not target for local,target,remote in expected):raise ValueError("Invalid relationship")
    actual={(tuple(row.get("constrained_columns") or ()),row.get("referred_table"),tuple(row.get("referred_columns") or ())) for row in inspector.get_foreign_keys(table,schema=schema)}
    return sorted(expected-actual)
