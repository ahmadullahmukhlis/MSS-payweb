from sqlalchemy import inspect
from .schema import identifier
ACTIONS=frozenset(("NO ACTION","RESTRICT","CASCADE","SET NULL","SET DEFAULT"))

def verify_actions(db,table,expected,*,schema=None):
    identifier(table)
    if not isinstance(expected,dict) or not 1<=len(expected)<=100: raise ValueError("Invalid foreign key contract")
    for columns,actions in expected.items():
        if not isinstance(columns,tuple) or not 1<=len(columns)<=32 or any(not isinstance(c,str) for c in columns) or len(set(columns))!=len(columns):
            raise ValueError("Invalid foreign key columns")
        for c in columns: identifier(c)
        if not isinstance(actions,dict) or not actions or not actions.keys()<={"ondelete","onupdate"} or any(not isinstance(v,str) or v.upper() not in ACTIONS for v in actions.values()):
            raise ValueError("Invalid foreign key action")
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema): raise ValueError("Unknown table")
    actual={}
    for fk in inspector.get_foreign_keys(table,schema=schema):
        key=tuple(fk["constrained_columns"])
        if key in actual: raise ValueError("Ambiguous foreign key")
        options=fk.get("options") or {}
        actual[key]={k:str(options.get(k) or "NO ACTION").upper() for k in ("ondelete","onupdate")}
    for columns,actions in expected.items():
        if columns not in actual or any(actual[columns].get(k)!=v.upper() for k,v in actions.items()):
            raise ValueError("Foreign key action mismatch")
    return actual
