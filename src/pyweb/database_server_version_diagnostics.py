def _version(value):
    if not isinstance(value,(tuple,list)) or not 1<=len(value)<=16 or any(type(n) is not int or n<0 for n in value):raise ValueError("Invalid numeric server version")
    return tuple(value)

def server_version(db):
    with db.engine.connect() as connection:
        dialect=connection.dialect
        version=dialect.server_version_info
        return {"dialect":dialect.name,"driver":dialect.driver,"version":list(version) if version is not None else None}

def require_server_version(db,minimum,*,dialect=None):
    required=_version(minimum)
    if dialect is not None and (not isinstance(dialect,str) or not dialect):raise ValueError("Invalid dialect")
    info=server_version(db)
    if dialect is not None and info["dialect"]!=dialect:raise RuntimeError("Unexpected database dialect")
    if info["version"] is None:raise RuntimeError("Database server version unavailable")
    actual=_version(info["version"])
    length=max(len(actual),len(required))
    if actual+(0,)*(length-len(actual))<required+(0,)*(length-len(required)):raise RuntimeError("Database server version below minimum")
    return info
