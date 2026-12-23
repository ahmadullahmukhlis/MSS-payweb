from itertools import islice

def isolation_level(db):
    with db.engine.connect() as connection:level=connection.get_isolation_level()
    if not isinstance(level,str) or not level.strip():raise RuntimeError("Isolation unavailable")
    return level

def require_isolation(db,allowed,*,normalize=False):
    if isinstance(allowed,(str,bytes)) or type(normalize) is not bool:raise ValueError("Invalid isolation policy")
    values=tuple(islice(allowed,33))
    if len(values)>32 or any(not isinstance(v,str) or not v.strip() or len(v)>128 for v in values):raise ValueError("Invalid isolation policy")
    canonical=lambda v:" ".join(v.upper().split()) if normalize else v
    level=isolation_level(db)
    if canonical(level) not in {canonical(v) for v in values}:raise RuntimeError("Unexpected database isolation level")
    return level

def isolation_canonical(value):
    if not isinstance(value,str) or not value.strip() or len(value)>128: raise ValueError("Invalid isolation level")
    return " ".join(value.upper().split())

def isolation_supported(db):
    with db.engine.connect() as c:
        return tuple(sorted({isolation_canonical(v) for v in c.dialect.get_isolation_level_values(c.connection.driver_connection)}))

def isolation_available(db,level):
    return isolation_canonical(level) in isolation_supported(db)

def isolation_require_supported(db,level):
    level=isolation_canonical(level)
    if not isolation_available(db,level): raise ValueError("Unsupported isolation level")
    return level

def isolation_report(db):
    return {"dialect":db.engine.dialect.name,"current":isolation_canonical(isolation_level(db)),"supported":isolation_supported(db)}

def isolation_policy(db,allowed):
    values=tuple(islice(allowed,33))
    if not 1<=len(values)<=32: raise ValueError("Invalid policy")
    values=tuple(isolation_canonical(v) for v in values)
    current=isolation_canonical(isolation_level(db))
    return {"current":current,"allowed":values,"ready":current in values}

def isolation_probe_level(db,level):
    level=isolation_require_supported(db,level)
    with db.engine.connect() as conn:
        conn=conn.execution_options(isolation_level=level)
        return isolation_canonical(conn.get_isolation_level())

def isolation_probe_all(db,*,maximum=16):
    if type(maximum) is not int or not 1<=maximum<=32: raise ValueError("Invalid budget")
    levels=isolation_supported(db)
    if len(levels)>maximum: raise ValueError("Isolation inventory exceeds budget")
    return {v:isolation_probe_level(db,v) for v in levels if v!="AUTOCOMMIT"}

def isolation_require_default(db,expected):
    expected=isolation_canonical(expected)
    actual=isolation_canonical(isolation_level(db))
    if actual!=expected: raise RuntimeError("Isolation mismatch")
    return actual

def isolation_compare(before,after):
    a,b=set(before["supported"]),set(after["supported"])
    return {"current_changed":before["current"]!=after["current"],"added":tuple(sorted(b-a)),"removed":tuple(sorted(a-b))}
