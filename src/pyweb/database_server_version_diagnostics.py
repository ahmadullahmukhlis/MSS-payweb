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

def numeric_version(value):
    if not isinstance(value,(list,tuple)) or not 1<=len(value)<=8 or any(type(v) is not int or v<0 for v in value):raise ValueError("Numeric version required")
    return tuple(value)

def compare_versions(left,right):
    a=numeric_version(left);b=numeric_version(right)
    size=max(len(a),len(b));a+= (0,)*(size-len(a));b+=(0,)*(size-len(b))
    return (a>b)-(a<b)

def version_at_least(info,minimum):
    numeric_version(minimum)
    return info["version"] is not None and compare_versions(info["version"],minimum)>=0

def version_below(info,maximum):
    numeric_version(maximum)
    return info["version"] is not None and compare_versions(info["version"],maximum)<0

def version_in_range(info,minimum,maximum):
    if compare_versions(minimum,maximum)>=0:raise ValueError("Invalid version range")
    return version_at_least(info,minimum) and version_below(info,maximum)

def require_dialect(info,dialect):
    if info["dialect"]!=dialect:raise RuntimeError("Database dialect mismatch")
    return info

def version_string(info):
    version=info["version"]
    return None if version is None else ".".join(map(str,numeric_version(version)))

def compatibility_report(info,*,dialect,minimum,maximum=None):
    version_ok=version_at_least(info,minimum) if maximum is None else version_in_range(info,minimum,maximum)
    return {"dialect":info["dialect"],"driver":info["driver"],"version":version_string(info),"dialect_matches":info["dialect"]==dialect,"version_matches":version_ok,"compatible":info["dialect"]==dialect and version_ok}

def database_compatibility(db,**policy):
    return compatibility_report(server_version(db),**policy)

def require_compatible_database(db,**policy):
    result=database_compatibility(db,**policy)
    if not result["compatible"]:raise RuntimeError("Database version incompatible")
    return result

