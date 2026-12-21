from sqlalchemy import text

def lock_timeout(session,milliseconds):
    if type(milliseconds) is not int or not 1<=milliseconds<=3600000:raise ValueError("Invalid timeout")
    if not session.in_transaction():raise RuntimeError("Transaction required")
    if session.get_bind().dialect.name!="postgresql":raise NotImplementedError("PostgreSQL required")
    session.execute(text("SELECT set_config('lock_timeout', :duration, true)"),{"duration":str(milliseconds)+"ms"})

def timeout_milliseconds(value,*,allow_zero=False):
    import re
    if type(allow_zero) is not bool: raise ValueError("Invalid zero policy")
    if type(value) is int: result=value
    elif isinstance(value,str) and (match:=re.fullmatch(r"([0-9]{1,10})(ms|s|min|h)?",value.strip())):
        result=int(match.group(1))*{None:1,"ms":1,"s":1000,"min":60000,"h":3600000}[match.group(2)]
    else: raise ValueError("Invalid timeout")
    if not (0 if allow_zero else 1)<=result<=3600000: raise ValueError("Timeout outside budget")
    return result

def lock_timeout_supported(db):
    return db.engine.dialect.name=="postgresql"

def require_lock_transaction(session):
    if not session.in_transaction(): raise RuntimeError("Transaction required")
    if session.get_bind().dialect.name!="postgresql": raise NotImplementedError("PostgreSQL required")
    return session

def lock_timeout_current(session):
    require_lock_transaction(session)
    return timeout_milliseconds(session.execute(text("SHOW lock_timeout")).scalar_one(),allow_zero=True)

def lock_timeout_set(session,value):
    require_lock_transaction(session)
    duration=timeout_milliseconds(value,allow_zero=True)
    session.execute(text("SELECT set_config('lock_timeout', :duration, true)"),{"duration":str(duration)+"ms"})
    return duration

def lock_timeout_reset(session):
    return lock_timeout_set(session,0)

def lock_timeout_report(session):
    value=lock_timeout_current(session)
    return {"milliseconds":value,"enabled":value>0}

def lock_timeout_scope(session,value):
    from contextlib import contextmanager
    @contextmanager
    def scope():
        previous=lock_timeout_current(session)
        lock_timeout_set(session,value)
        try: yield session
        finally:
            if session.is_active: lock_timeout_set(session,previous)
    return scope()

def lock_timeout_run(db,value,callback):
    from .orm_tools import sync_call
    if not callable(callback): raise TypeError("Expected callback")
    duration=timeout_milliseconds(value)
    with db.transaction() as session:
        lock_timeout_set(session,duration)
        return sync_call(callback,session)

def lock_timeout_dependency(db,value):
    duration=timeout_milliseconds(value)
    def dependency():
        with db.transaction() as session:
            lock_timeout_set(session,duration)
            yield session
    return dependency
