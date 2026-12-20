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

def normalize_action(action):
    if not isinstance(action,str) or action.upper() not in ("NO ACTION","RESTRICT","CASCADE","SET NULL","SET DEFAULT"):raise ValueError("Invalid referential action")
    return action.upper()

def action_inventory(db,table,*,schema=None):
    return verify_actions(db,table,{},schema=schema)

def keys_with_action(inventory,action,*,event="ondelete"):
    if event not in ("ondelete","onupdate"):raise ValueError("Invalid event")
    target=normalize_action(action)
    return tuple(sorted(k for k,v in inventory.items() if v.get(event)==target))

def delete_cascades(inventory):
    return keys_with_action(inventory,"CASCADE")

def nullifying_keys(inventory):
    return keys_with_action(inventory,"SET NULL")

def action_mismatches(inventory,expected):
    result={}
    for columns,policy in expected.items():
        if not isinstance(columns,(list,tuple)) or not columns or not isinstance(policy,dict) or not policy or not set(policy)<={"ondelete","onupdate"}:raise ValueError("Invalid action contract")
        wanted={k:normalize_action(v) for k,v in policy.items()};actual=inventory.get(tuple(columns))
        if actual is None or any(actual.get(k)!=v for k,v in wanted.items()):result[tuple(columns)]={"expected":wanted,"actual":actual}
    return result

def action_changes(previous,current):
    return {k:{"before":previous.get(k),"after":current.get(k)} for k in sorted(previous.keys()|current.keys()) if previous.get(k)!=current.get(k)}

def action_summary(inventory):
    from collections import Counter
    return {event:dict(Counter(v[event] for v in inventory.values())) for event in ("ondelete","onupdate")}

def action_report(db,table,expected,*,schema=None):
    actual=action_inventory(db,table,schema=schema)
    return {"inventory":actual,"mismatches":action_mismatches(actual,expected),"summary":action_summary(actual)}

def require_no_delete_cascades(inventory):
    if delete_cascades(inventory):raise ValueError("Unexpected delete cascade")
    return True

