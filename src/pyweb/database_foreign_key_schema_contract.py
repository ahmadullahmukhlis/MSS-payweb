from sqlalchemy import inspect
def missing_foreign_keys(db,table,required,*,schema=None):
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema):raise ValueError("Unknown table")
    expected={(tuple(local),target,tuple(remote)) for local,target,remote in required}
    if any(not local or not remote or len(local)!=len(remote) or not target for local,target,remote in expected):raise ValueError("Invalid relationship")
    actual={(tuple(row.get("constrained_columns") or ()),row.get("referred_table"),tuple(row.get("referred_columns") or ())) for row in inspector.get_foreign_keys(table,schema=schema)}
    return sorted(expected-actual)

def foreign_key_inventory(db,table,*,schema=None):
    inspector=inspect(db.engine)
    if not inspector.has_table(table,schema=schema): raise ValueError('Unknown table')
    return tuple(sorted((tuple(r['constrained_columns']),r['referred_table'],tuple(r['referred_columns'])) for r in inspector.get_foreign_keys(table,schema=schema)))

def foreign_key_count(db,table,*,schema=None):
    return len(foreign_key_inventory(db,table,schema=schema))

def foreign_key_targets(db,table,*,schema=None):
    return tuple(sorted({target for _,target,_ in foreign_key_inventory(db,table,schema=schema)}))

def foreign_key_local_columns(db,table,*,schema=None):
    return tuple(sorted({c for cols,_,_ in foreign_key_inventory(db,table,schema=schema) for c in cols}))

def foreign_keys_to(db,table,target,*,schema=None):
    return tuple(r for r in foreign_key_inventory(db,table,schema=schema) if r[1]==target)

def foreign_key_report(db,table,required,*,schema=None):
    actual=foreign_key_inventory(db,table,schema=schema);missing=missing_foreign_keys(db,table,required,schema=schema)
    return {'inventory':actual,'missing':tuple(missing),'valid':not missing}

def require_foreign_keys(db,table,required,*,schema=None):
    report=foreign_key_report(db,table,required,schema=schema)
    if not report['valid']: raise ValueError('Required relationship missing')
    return report['inventory']

def foreign_key_changes(previous,current):
    a,b=set(previous),set(current)
    return {'added':tuple(sorted(b-a)),'removed':tuple(sorted(a-b)),'retained':tuple(sorted(a&b))}

def foreign_key_batch(db,tables,*,schema=None):
    if not isinstance(tables,(list,tuple)) or len(tables)>100 or any(not isinstance(t,str) or not t for t in tables) or len(set(tables))!=len(tables): raise ValueError('Invalid tables')
    return {t:foreign_key_inventory(db,t,schema=schema) for t in tables}

def foreign_key_reverse_inventory(db,tables,*,schema=None):
    result={}
    for table,rows in foreign_key_batch(db,tables,schema=schema).items():
        for local,target,remote in rows: result.setdefault(target,[]).append((table,local,remote))
    return {k:tuple(sorted(v)) for k,v in result.items()}
