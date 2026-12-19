from sqlalchemy import inspect
from itertools import islice

def unique_groups(db,table,*,schema=None):
    inspector=inspect(db.engine)
    if not isinstance(table,str) or not table or not inspector.has_table(table,schema=schema): raise ValueError("Unknown table")
    groups=set()
    def add(columns):
        if columns and all(isinstance(c,str) for c in columns): groups.add(frozenset(columns))
    add(inspector.get_pk_constraint(table,schema=schema).get("constrained_columns") or [])
    for row in inspector.get_unique_constraints(table,schema=schema): add(row.get("column_names") or [])
    for row in inspector.get_indexes(table,schema=schema):
        options=row.get("dialect_options") or {}
        if row.get("unique") and not any(k.endswith("_where") and v is not None for k,v in options.items()): add(row.get("column_names") or [])
    return groups

def require_unique_groups(db,table,expected,*,schema=None):
    if isinstance(expected,str): raise ValueError("Invalid unique requirements")
    groups=list(islice(expected,101))
    if not 1<=len(groups)<=100: raise ValueError("Invalid unique requirements")
    wanted=set()
    for group in groups:
        if isinstance(group,str): raise ValueError("Invalid unique column group")
        columns=list(islice(group,33))
        if not 1<=len(columns)<=32 or any(not isinstance(c,str) or not c for c in columns) or len(set(columns))!=len(columns): raise ValueError("Invalid unique column group")
        wanted.add(frozenset(columns))
    if not wanted<=unique_groups(db,table,schema=schema): raise ValueError("Missing unique column group")
    return True
