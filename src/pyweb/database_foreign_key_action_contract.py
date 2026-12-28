from sqlalchemy import inspect
from .schema import identifier
ACTIONS=frozenset(("NO ACTION","RESTRICT","CASCADE","SET NULL","SET DEFAULT"))

def _sqlite_action_inventory(connection,table,schema):
    """Read SQLite's authoritative FK action metadata, including inline FKs.

    SQLAlchemy's DDL reflection can omit actions for inline REFERENCES clauses.
    Group PRAGMA rows by constraint ID and preserve composite column order.
    """
    quote=connection.dialect.identifier_preparer.quote_identifier
    target=(quote(schema)+"." if schema is not None else "")+"foreign_key_list("+quote(table)+")"
    result=connection.exec_driver_sql("PRAGMA "+target)
    try:
        groups={}
        for row in result.mappings():
            groups.setdefault(row["id"],[]).append(dict(row))
    finally:
        result.close()
    actual={}
    for rows in groups.values():
        rows.sort(key=lambda row:row["seq"])
        key=tuple(row["from"] for row in rows)
        if key in actual:raise ValueError("Ambiguous foreign key")
        actions={k:normalize_action(rows[0][v]) for k,v in (("ondelete","on_delete"),("onupdate","on_update"))}
        if any(normalize_action(row[v])!=actions[k] for row in rows for k,v in (("ondelete","on_delete"),("onupdate","on_update"))):
            raise ValueError("Inconsistent foreign key actions")
        actual[key]=actions
    return actual

def verify_actions(db,table,expected,*,schema=None):
    identifier(table)
    if not isinstance(expected,dict) or len(expected)>100: raise ValueError("Invalid foreign key contract")
    for columns,actions in expected.items():
        if not isinstance(columns,tuple) or not 1<=len(columns)<=32 or any(not isinstance(c,str) for c in columns) or len(set(columns))!=len(columns):
            raise ValueError("Invalid foreign key columns")
        for c in columns: identifier(c)
        if not isinstance(actions,dict) or not actions or not actions.keys()<={"ondelete","onupdate"} or any(not isinstance(v,str) or v.upper() not in ACTIONS for v in actions.values()):
            raise ValueError("Invalid foreign key action")
    with db.engine.connect() as connection:
        inspector=inspect(connection)
        if not inspector.has_table(table,schema=schema): raise ValueError("Unknown table")
        if connection.dialect.name=="sqlite":
            actual=_sqlite_action_inventory(connection,table,schema)
        else:
            actual={}
            for fk in inspector.get_foreign_keys(table,schema=schema):
                key=tuple(fk["constrained_columns"])
                if key in actual: raise ValueError("Ambiguous foreign key")
                options=fk.get("options") or {}
                actual[key]={k:normalize_action(options.get(k) or "NO ACTION") for k in ("ondelete","onupdate")}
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


def foreign_key_action_inventory(db,table,*,schema=None):
    return action_inventory(db,table,schema=schema)


def action_contract(inventory):
    if not isinstance(inventory,dict) or len(inventory)>100: raise ValueError('Invalid inventory')
    result={}
    for cols,actions in inventory.items():
        if not isinstance(cols,tuple) or not cols or not isinstance(actions,dict) or set(actions)!={'ondelete','onupdate'}: raise ValueError('Invalid action row')
        result[cols]={k:normalize_action(v) for k,v in actions.items()}
    return result


def action_inventory_document(inventory):
    return [{'columns':list(k),**v} for k,v in sorted(action_contract(inventory).items())]


def action_inventory_from_document(document):
    if not isinstance(document,(list,tuple)) or len(document)>100: raise ValueError('Invalid document')
    result={}
    for row in document:
        if not isinstance(row,dict) or set(row)!={'columns','ondelete','onupdate'} or not isinstance(row['columns'],list) or any(not isinstance(v,str) or not v for v in row['columns']): raise ValueError('Invalid action row')
        key=tuple(row['columns'])
        if key in result: raise ValueError('Duplicate foreign key')
        result[key]={k:row[k] for k in ('ondelete','onupdate')}
    return action_contract(result)


def action_policy_violations(inventory,*,allowed_delete,allowed_update):
    a,b=({normalize_action(v) for v in x} for x in (allowed_delete,allowed_update))
    return tuple(k for k,v in action_contract(inventory).items() if v['ondelete'] not in a or v['onupdate'] not in b)


def require_action_policy(inventory,**policy):
    if action_policy_violations(inventory,**policy): raise ValueError('Referential action denied')
    return inventory


def foreign_key_action_batch(db,tables,*,schema=None):
    if not isinstance(tables,(list,tuple)) or len(tables)>100 or len(set(tables))!=len(tables): raise ValueError('Invalid tables')
    return {k:action_inventory(db,k,schema=schema) for k in tables}


def foreign_key_action_gate(db,requirements,*,schema=None):
    if not isinstance(requirements,dict) or len(requirements)>100: raise ValueError('Invalid requirements')
    return lambda:all(not action_report(db,k,v,schema=schema)['mismatches'] for k,v in requirements.items())


def action_destructive_keys(inventory):
    return tuple(k for k,v in action_contract(inventory).items() if v['ondelete'] in ('CASCADE','SET NULL','SET DEFAULT'))


def action_inventory_equal(before,after):
    return action_contract(before)==action_contract(after)

def action_count(inventory):
    return len(action_contract(inventory))

def action_for_columns(inventory,columns):
    if not isinstance(columns,(tuple,list)) or not columns: raise ValueError('Invalid columns')
    return action_contract(inventory)[tuple(columns)]

def action_update_cascades(inventory):
    return keys_with_action(action_contract(inventory),'CASCADE',event='onupdate')

def action_select_columns(inventory,column):
    if not isinstance(column,str) or not column: raise ValueError('Invalid column')
    return {k:v for k,v in action_contract(inventory).items() if column in k}

def action_composite_keys(inventory):
    return tuple(sorted(k for k in action_contract(inventory) if len(k)>1))

def action_missing_keys(inventory,keys):
    actual=action_contract(inventory)
    if not isinstance(keys,(tuple,list)) or len(keys)>100: raise ValueError('Invalid key selection')
    return tuple(k for k in map(tuple,keys) if k not in actual)

def action_require_exact(inventory,expected):
    actual,wanted=map(action_contract,(inventory,expected))
    if actual!=wanted: raise ValueError('Action inventory mismatch')
    return actual

def action_policy_report(inventory,*,allowed_delete,allowed_update):
    actual=action_contract(inventory);bad=action_policy_violations(actual,allowed_delete=allowed_delete,allowed_update=allowed_update)
    return {'count':len(actual),'violations':bad,'valid':not bad}

def action_diff_report(previous,current):
    a,b=map(action_contract,(previous,current))
    return {'added':tuple(sorted(b.keys()-a.keys())),'removed':tuple(sorted(a.keys()-b.keys())),'changed':tuple(sorted(k for k in a.keys()&b.keys() if a[k]!=b[k]))}

def action_require_no_update_cascades(inventory):
    if action_update_cascades(inventory): raise ValueError('Unexpected update cascade')
    return action_contract(inventory)

def action_snapshot(tables,*,schema=None):
    if not isinstance(tables,dict) or not 1<=len(tables)<=100 or any(not isinstance(k,str) or not k for k in tables):raise ValueError("Invalid snapshot")
    if schema is not None and (not isinstance(schema,str) or not schema):raise ValueError("Invalid schema")
    return {"schema":schema,"tables":{k:action_inventory_document(v) for k,v in tables.items()}}

def action_snapshot_validate(snapshot):
    if not isinstance(snapshot,dict) or set(snapshot)!={"schema","tables"} or not isinstance(snapshot["tables"],dict):raise ValueError("Invalid snapshot")
    return action_snapshot({k:action_inventory_from_document(v) for k,v in snapshot["tables"].items()},schema=snapshot["schema"])

def action_snapshot_capture(db,tables,*,schema=None):
    return action_snapshot(foreign_key_action_batch(db,tables,schema=schema),schema=schema)

def action_snapshot_digest(snapshot):
    import json,hashlib
    return hashlib.sha256(json.dumps(action_snapshot_validate(snapshot),sort_keys=True,separators=(",",":")).encode()).hexdigest()

def action_snapshot_diff(previous,current):
    a,b=map(action_snapshot_validate,(previous,current))
    if a["schema"]!=b["schema"]:raise ValueError("Schema mismatch")
    x,y=a["tables"],b["tables"]
    return {"added":tuple(sorted(y.keys()-x.keys())),"removed":tuple(sorted(x.keys()-y.keys())),"changed":{k:action_diff_report(action_inventory_from_document(x[k]),action_inventory_from_document(y[k])) for k in sorted(x.keys()&y.keys()) if x[k]!=y[k]}}

def action_snapshot_destructive(snapshot):
    row=action_snapshot_validate(snapshot)
    return {k:action_destructive_keys(action_inventory_from_document(v)) for k,v in row["tables"].items()}

def action_snapshot_new_destructive(previous,current):
    a,b=map(action_snapshot_validate,(previous,current))
    if a["schema"]!=b["schema"]:raise ValueError("Schema mismatch")
    result={}
    for table,rows in b["tables"].items():
        old=action_inventory_from_document(a["tables"].get(table,[]))
        new=action_inventory_from_document(rows)
        changed=tuple(k for k in action_destructive_keys(new) if old.get(k,{}).get("ondelete")!=new[k]["ondelete"])
        if changed:result[table]=changed
    return result

def action_snapshot_require_no_new_destructive(previous,current):
    if action_snapshot_new_destructive(previous,current):raise RuntimeError("New destructive referential actions")
    return current

def action_snapshot_report(snapshot):
    row=action_snapshot_validate(snapshot)
    return {"tables":len(row["tables"]),"keys":sum(len(v) for v in row["tables"].values()),"destructive":sum(map(len,action_snapshot_destructive(row).values())),"sha256":action_snapshot_digest(row)}

def action_snapshot_verify(db,snapshot):
    row=action_snapshot_validate(snapshot)
    current=action_snapshot_capture(db,list(row["tables"]),schema=row["schema"])
    if any(action_snapshot_diff(row,current).values()):raise RuntimeError("Referential action drift")
    return current
