from sqlalchemy import text
from contextlib import contextmanager
@contextmanager
def migration_lock(db,identity):
    if type(identity) is not int or not -(2**63)<=identity<2**63:raise ValueError("Invalid lock identity")
    if db.engine.dialect.name!="postgresql":raise ValueError("PostgreSQL required")
    with db.transaction() as s:
        acquired=s.scalar(text("SELECT pg_try_advisory_xact_lock(:key)"),{"key":identity})
        if acquired is not True:raise RuntimeError("Migration lock unavailable")
        yield s

def validate_lock_name(name):
    import re
    if not isinstance(name,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",name):raise ValueError("Invalid lock namespace")
    return name

def lock_identity(namespace,name):
    import hashlib,json
    raw=json.dumps([validate_lock_name(namespace),validate_lock_name(name)],separators=(",",":")).encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8],"big",signed=True)

def lock_plan(namespace,names):
    validate_lock_name(namespace)
    if not isinstance(names,(tuple,list)) or not 1<=len(names)<=32:raise ValueError("Invalid lock selection")
    identities=tuple(lock_identity(namespace,n) for n in names)
    if len(set(identities))!=len(identities):raise ValueError("Duplicate lock")
    return tuple(sorted(identities))

@contextmanager
def named_migration_lock(db,namespace,name):
    with migration_lock(db,lock_identity(namespace,name)) as session:yield session

@contextmanager
def migration_locks(db,namespace,names):
    identities=lock_plan(namespace,names)
    if db.engine.dialect.name!="postgresql":raise ValueError("PostgreSQL required")
    with db.transaction() as session:
        for identity in identities:
            if session.scalar(text("SELECT pg_try_advisory_xact_lock(:key)"),{"key":identity}) is not True:raise RuntimeError("Migration lock unavailable")
        yield session

def execute_locked(db,namespace,name,callback):
    if not callable(callback):raise TypeError("Migration callback required")
    with named_migration_lock(db,namespace,name) as session:return callback(session)

def validate_steps(steps):
    if not isinstance(steps,(tuple,list)) or not 1<=len(steps)<=100:raise ValueError("Invalid migration steps")
    rows=tuple((validate_lock_name(n),callback) for n,callback in steps)
    if len({n for n,_ in rows})!=len(rows) or any(not callable(c) for _,c in rows):raise ValueError("Invalid migration step")
    return rows

def execute_steps(db,namespace,steps):
    rows=validate_steps(steps)
    with migration_locks(db,namespace,[n for n,_ in rows]) as session:
        return tuple((name,callback(session)) for name,callback in rows)

def lock_plan_report(namespace,names):
    identities=lock_plan(namespace,names)
    return {"namespace":namespace,"count":len(identities),"identities":identities}

def require_lock_separation(namespace,groups):
    if not isinstance(groups,dict) or not 1<=len(groups)<=32:raise ValueError("Invalid lock groups")
    seen=set()
    for group,names in groups.items():
        validate_lock_name(group);keys=set(lock_plan(namespace,names))
        if seen&keys:raise ValueError("Overlapping lock groups")
        seen.update(keys)
    return True
