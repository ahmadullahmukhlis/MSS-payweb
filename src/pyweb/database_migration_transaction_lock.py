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

class MigrationLockUnavailable(RuntimeError):
    pass

def migration_retry_policy(*,attempts=3,delay=0.1):
    import math
    if type(attempts) is not int or not 1<=attempts<=10 or type(delay) not in (int,float) or not math.isfinite(delay) or not 0<=delay<=10:raise ValueError("Invalid retry policy")
    return {"attempts":attempts,"delay":delay}

def migration_lock_supported(db):
    return db.engine.dialect.name=="postgresql"

def migration_try_lock(session,identity):
    if type(identity) is not int or not -(2**63)<=identity<2**63:raise ValueError("Invalid lock identity")
    if not session.in_transaction():raise RuntimeError("Active transaction required")
    if session.get_bind().dialect.name!="postgresql":raise ValueError("PostgreSQL required")
    return session.scalar(text("SELECT pg_try_advisory_xact_lock(:key)"),{"key":identity}) is True

@contextmanager
def migration_lock_scope(db,namespace,names):
    keys=lock_plan(namespace,names)
    if not migration_lock_supported(db):raise ValueError("PostgreSQL required")
    with db.transaction() as session:
        for identity in keys:
            if not migration_try_lock(session,identity):raise MigrationLockUnavailable("Migration lock unavailable")
        yield session

def migration_retry_execute(db,namespace,names,callback,*,policy=None,pause=None):
    from time import sleep
    from .orm_tools import sync_call
    policy=migration_retry_policy(**(policy or {}));pause=sleep if pause is None else pause
    if not callable(callback) or not callable(pause):raise TypeError("Expected callbacks")
    lock_plan(namespace,names);names=tuple(names)
    for attempt in range(policy["attempts"]):
        entered=False
        try:
            with migration_lock_scope(db,namespace,names) as session:
                entered=True
                return sync_call(callback,session)
        except MigrationLockUnavailable:
            if entered or attempt+1==policy["attempts"]:raise
        sync_call(pause,policy["delay"])

def migration_verified_steps(db,namespace,steps,verify,*,policy=None,pause=None):
    from .orm_tools import sync_call
    rows=validate_steps(steps)
    if not callable(verify):raise TypeError("Expected verification")
    def execute(session):
        results=tuple((name,sync_call(callback,session)) for name,callback in rows)
        if sync_call(verify,session,results) is not True:raise RuntimeError("Migration verification failed")
        return results
    return migration_retry_execute(db,namespace,[name for name,_ in rows],execute,policy=policy,pause=pause)

def migration_lock_dependency(db,namespace,names):
    lock_plan(namespace,names);names=tuple(names)
    def dependency():
        with migration_lock_scope(db,namespace,names) as session:yield session
    return dependency

def migration_lock_checked(db,namespace,names,callback,authorize,*,actor):
    from .orm_tools import sync_call
    lock_plan(namespace,names);names=tuple(names)
    if actor is None or not callable(authorize) or sync_call(authorize,actor,namespace,names) is not True:raise PermissionError("Migration denied")
    return migration_retry_execute(db,namespace,names,callback)

def migration_lock_inventory(namespace,names):
    keys=lock_plan(namespace,names)
    return {"namespace":namespace,"locks":keys,"count":len(keys)}

def migration_lock_require_available(db,namespace,names):
    with migration_lock_scope(db,namespace,names):return migration_lock_inventory(namespace,names)
