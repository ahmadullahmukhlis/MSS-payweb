from sqlalchemy import update

class ConcurrentUpdateError(RuntimeError):
    pass

def optimistic_update(session, model, identity, expected_version, values, *, version_field="version"):
    values=validate_versioned_write(model,identity,expected_version,values,version_field=version_field)
    if version_field in values or set(identity)&set(values):
        raise ValueError("Identity and version cannot be assigned")
    if version_field in identity:
        raise ValueError("Version cannot be identity")
    version=getattr(model,version_field)
    statement=update(model).where(*(getattr(model,k)==v for k,v in identity.items()),version==expected_version).values(**values,**{version_field:expected_version+1})
    result=session.execute(statement)
    if result.rowcount!=1:
        raise ConcurrentUpdateError("Expected exactly one matching row; roll back transaction")
    return expected_version+1

def versioned_fields(model,version_field='version'):
    from sqlalchemy import inspect,Integer
    mapper=inspect(model); columns={p.key:p.columns[0] for p in mapper.column_attrs if len(p.columns)==1}; pk=tuple(mapper.get_property_by_column(c).key for c in mapper.primary_key)
    if version_field not in columns or version_field in pk or not isinstance(columns[version_field].type,Integer): raise ValueError("Invalid version field")
    return {"identity":pk,"version":version_field,"writable":tuple(k for k in columns if k not in pk and k!=version_field)}

def validate_versioned_write(model,identity,version,values,*,version_field='version',allowed=None):
    contract=versioned_fields(model,version_field)
    if not isinstance(identity,dict) or set(identity)!=set(contract["identity"]) or any(v is None for v in identity.values()) or type(version) is not int or version<0 or not isinstance(values,dict) or not values or not values.keys()<=set(contract["writable"]): raise ValueError("Invalid versioned write")
    if allowed is not None and not values.keys()<=set(allowed): raise PermissionError("Write field denied")
    return dict(values)

def optimistic_update_checked(session,model,identity,expected_version,values,*,version_field='version',allowed=None):
    from .database_transactions import require_transaction
    values=validate_versioned_write(model,identity,expected_version,values,version_field=version_field,allowed=allowed)
    require_transaction(session)
    if session.new or session.dirty or session.deleted: raise RuntimeError("Flush pending changes first")
    with session.begin_nested(): return optimistic_update(session,model,identity,expected_version,values,version_field=version_field)

def optimistic_try_update(session,model,identity,expected_version,values,**options):
    try: return {"updated":True,"version":optimistic_update_checked(session,model,identity,expected_version,values,**options)}
    except ConcurrentUpdateError: return {"updated":False,"version":None}

def optimistic_version(session,model,identity,*,version_field='version'):
    from sqlalchemy import select
    contract=versioned_fields(model,version_field)
    if not isinstance(identity,dict) or set(identity)!=set(contract["identity"]) or any(v is None for v in identity.values()): raise ValueError("Invalid identity")
    return session.execute(select(getattr(model,version_field)).where(*(getattr(model,k)==v for k,v in identity.items()))).scalar_one_or_none()

def optimistic_matches(session,model,identity,expected_version,**options):
    if type(expected_version) is not int or expected_version<0: raise ValueError("Invalid version")
    return optimistic_version(session,model,identity,**options)==expected_version

def optimistic_require_version(session,model,identity,expected_version,**options):
    if not optimistic_matches(session,model,identity,expected_version,**options): raise ConcurrentUpdateError("Version conflict")
    return expected_version

def optimistic_batch(session,model,writes,*,version_field='version',allowed=None,maximum=100):
    from itertools import islice
    from .database_transactions import require_transaction
    if type(maximum) is not int or not 1<=maximum<=1000: raise ValueError("Invalid batch budget")
    rows=tuple(islice(writes,maximum+1))
    if len(rows)>maximum: raise ValueError("Batch budget exceeded")
    for identity,version,values in rows: validate_versioned_write(model,identity,version,values,version_field=version_field,allowed=allowed)
    require_transaction(session)
    if session.new or session.dirty or session.deleted: raise RuntimeError("Flush pending changes first")
    with session.begin_nested():
        return tuple(optimistic_update(session,model,i,v,x,version_field=version_field) for i,v,x in rows)

def optimistic_authorized_update(session,model,identity,expected_version,values,*,actor,authorize,**options):
    from .orm_tools import sync_call
    from copy import deepcopy
    if actor is None or not callable(authorize):raise PermissionError("Versioned write denied")
    identity=deepcopy(identity)
    values=deepcopy(validate_versioned_write(model,identity,expected_version,values,**options))
    if sync_call(authorize,actor,deepcopy(identity),deepcopy(values)) is not True:raise PermissionError("Versioned write denied")
    return optimistic_update_checked(session,model,identity,expected_version,values,**options)

def optimistic_touch(session,model,identity,expected_version,*,version_field='version'):
    from .database_transactions import require_transaction
    contract=versioned_fields(model,version_field)
    if not isinstance(identity,dict) or set(identity)!=set(contract["identity"]) or any(v is None for v in identity.values()) or type(expected_version) is not int or expected_version<0: raise ValueError("Invalid touch")
    require_transaction(session)
    if session.new or session.dirty or session.deleted: raise RuntimeError("Flush pending changes first")
    with session.begin_nested():
        stmt=update(model).where(*(getattr(model,k)==v for k,v in identity.items()),getattr(model,version_field)==expected_version).values(**{version_field:expected_version+1})
        if session.execute(stmt).rowcount!=1: raise ConcurrentUpdateError("Version conflict")
    return expected_version+1
