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

def foreign_key_action(value):
    if value is None:return 'NO ACTION'
    if not isinstance(value,str) or value.upper() not in ('NO ACTION','RESTRICT','CASCADE','SET NULL','SET DEFAULT'):raise ValueError('Invalid referential action')
    return value.upper()

def foreign_key_action_inventory(db,table,*,schema=None):
    from .database_foreign_key_action_contract import _sqlite_action_inventory
    with db.engine.connect() as connection:
        inspector=inspect(connection)
        if not inspector.has_table(table,schema=schema):raise ValueError('Unknown table')
        sqlite_actions=_sqlite_action_inventory(connection,table,schema) if connection.dialect.name=='sqlite' else None
        result=[]
        for r in inspector.get_foreign_keys(table,schema=schema):
            local=tuple(r['constrained_columns'])
            options=sqlite_actions[local] if sqlite_actions is not None else r.get('options') or {}
            result.append({'local':local,'target':r['referred_table'],'remote':tuple(r['referred_columns']),
                'schema':r.get('referred_schema'),'ondelete':foreign_key_action(options.get('ondelete')),
                'onupdate':foreign_key_action(options.get('onupdate'))})
        return tuple(result)

def foreign_key_action_contract(rows):
    from itertools import islice
    result={}
    for row in islice(rows,1001):
        if not isinstance(row,dict) or set(row)!={'local','target','remote','schema','ondelete','onupdate'} or not isinstance(row['local'],(tuple,list)) or not isinstance(row['remote'],(tuple,list)) or not row['local'] or len(row['local'])!=len(row['remote']) or any(not isinstance(v,str) or not v for v in (*row['local'],*row['remote'],row['target'])) or row['schema'] is not None and not isinstance(row['schema'],str):raise ValueError('Invalid relationship')
        key=(tuple(row['local']),row['schema'],row['target'],tuple(row['remote']))
        if key in result or len(result)>=1000:raise ValueError('Invalid relationship inventory')
        result[key]=(foreign_key_action(row['ondelete']),foreign_key_action(row['onupdate']))
    return result

def foreign_key_action_diff(before,after):
    a,b=foreign_key_action_contract(before),foreign_key_action_contract(after)
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':{k:{'before':a[k],'after':b[k]} for k in a.keys()&b.keys() if a[k]!=b[k]}}

def foreign_key_require_actions(db,table,expected,*,schema=None):
    actual=foreign_key_action_inventory(db,table,schema=schema);diff=foreign_key_action_diff(expected,actual)
    if any(diff.values()):raise ValueError('Foreign key action contract mismatch')
    return actual

def foreign_key_cascade_targets(rows):
    return tuple(sorted({key[2] for key,actions in foreign_key_action_contract(rows).items() if 'CASCADE' in actions}))

def foreign_key_require_no_cascade(rows):
    if foreign_key_cascade_targets(rows):raise ValueError('Cascade action denied')
    return rows

def foreign_key_action_batch(db,tables,*,schema=None):
    if not isinstance(tables,(tuple,list)) or not 1<=len(tables)<=100 or any(not isinstance(t,str) or not t for t in tables) or len(set(tables))!=len(tables):raise ValueError('Invalid tables')
    return {t:foreign_key_action_inventory(db,t,schema=schema) for t in tables}

def foreign_key_action_batch_diff(before,after):
    if not isinstance(before,dict) or not isinstance(after,dict) or before.keys()!=after.keys():raise ValueError('Table scopes differ')
    return {t:foreign_key_action_diff(before[t],after[t]) for t in before}

def foreign_key_action_release_gate(db,expected,*,schema=None):
    if not isinstance(expected,dict):raise ValueError('Expected table contracts')
    actual=foreign_key_action_batch(db,list(expected),schema=schema);diff=foreign_key_action_batch_diff(expected,actual)
    if any(any(row.values()) for row in diff.values()):raise ValueError('Referential action drift')
    return actual
