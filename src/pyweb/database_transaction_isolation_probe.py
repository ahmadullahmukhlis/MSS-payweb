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
