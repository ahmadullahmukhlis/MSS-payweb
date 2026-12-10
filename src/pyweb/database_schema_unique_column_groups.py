from sqlalchemy import inspect
def unique_groups(db,table,*,schema=None):
    inspector=inspect(db.engine)
    groups=set()
    for row in inspector.get_unique_constraints(table,schema=schema):
        columns=row.get("column_names") or []
        if columns and all(isinstance(c,str) for c in columns):groups.add(frozenset(columns))
    for row in inspector.get_indexes(table,schema=schema):
        columns=row.get("column_names") or []
        options=row.get("dialect_options") or {}
        if row.get("unique") and not any(k.endswith("_where") for k in options) and columns and all(isinstance(c,str) for c in columns):groups.add(frozenset(columns))
    return groups
def require_unique_groups(db,table,expected,*,schema=None):
    if not {frozenset(group) for group in expected}<=unique_groups(db,table,schema=schema):raise ValueError("Missing unique column group")
    return True
