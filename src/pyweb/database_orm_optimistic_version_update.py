from sqlalchemy import update,inspect
def versioned_update(session,model,identity,expected,values,*,allowed,version="version"):
    mapper=inspect(model)
    if len(mapper.primary_key)!=1 or version not in mapper.column_attrs:raise ValueError("Single key and mapped version required")
    pk=mapper.primary_key[0]
    pk_name=mapper.get_property_by_column(pk).key
    if type(expected) is not int or expected<0 or not values or not set(values)<=set(allowed) or set(values)&{pk_name,version} or not set(values)<=set(mapper.column_attrs.keys()):raise ValueError("Invalid update")
    stmt=update(model).where(pk==identity,getattr(model,version)==expected).values(**values,**{version:expected+1})
    return session.execute(stmt).rowcount==1

class VersionConflict(RuntimeError):
    """The record was missing or its version changed."""

def version_contract(model,allowed,version="version"):
    mapper=inspect(model)
    if len(mapper.primary_key)!=1 or version not in mapper.column_attrs:
        raise ValueError("Single primary key and version column required")
    if not isinstance(allowed,(list,tuple,set,frozenset)) or not allowed or len(allowed)>100 or any(not isinstance(v,str) for v in allowed):
        raise ValueError("Invalid field allowlist")
    key=mapper.get_property_by_column(mapper.primary_key[0]).key
    fields=set(mapper.column_attrs.keys())
    if not set(allowed)<=fields-{key,version}:raise ValueError("Invalid mutable fields")
    return {"key":key,"version":version,"allowed":tuple(sorted(set(allowed)))}

def version_update_entry(model,identity,expected,values,*,allowed,version="version"):
    policy=version_contract(model,allowed,version)
    if identity is None or type(expected) is not int or not 0<=expected<2**63-1 or not isinstance(values,dict) or not values or not values.keys()<=set(policy["allowed"]):
        raise ValueError("Invalid versioned update")
    return {"identity":identity,"expected":expected,"values":dict(values)}

def version_update_required(session,model,identity,expected,values,*,allowed,version="version"):
    row=version_update_entry(model,identity,expected,values,allowed=allowed,version=version)
    if not versioned_update(session,model,**row,allowed=allowed,version=version):
        raise VersionConflict("Versioned update conflict")
    return expected+1

def version_read(session,model,identity,*,version="version"):
    from sqlalchemy import select
    mapper=inspect(model)
    if len(mapper.primary_key)!=1 or version not in mapper.column_attrs or identity is None:raise ValueError("Invalid version lookup")
    value=session.execute(select(getattr(model,version)).where(mapper.primary_key[0]==identity)).scalar_one_or_none()
    if value is not None and (type(value) is not int or value<0):raise ValueError("Invalid stored version")
    return value

def version_batch_plan(model,entries,*,allowed,version="version",maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=500:raise ValueError("Invalid batch limit")
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum:raise ValueError("Batch limit exceeded")
    result=[];seen=set()
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"identity","expected","values"}:raise ValueError("Invalid entry")
        entry=version_update_entry(model,**row,allowed=allowed,version=version)
        if entry["identity"] in seen:raise ValueError("Duplicate record")
        seen.add(entry["identity"]);result.append(entry)
    return tuple(result)

def version_batch_apply(session,model,entries,*,allowed,version="version",maximum=100):
    if not session.in_transaction():raise RuntimeError("Transaction required")
    rows=version_batch_plan(model,entries,allowed=allowed,version=version,maximum=maximum)
    with session.begin_nested():
        return tuple((r["identity"],version_update_required(session,model,**r,allowed=allowed,version=version)) for r in rows)

def version_batch_authorized(session,model,entries,*,actor,authorize,allowed,version="version",maximum=100):
    from .orm_tools import sync_call
    rows=version_batch_plan(model,entries,allowed=allowed,version=version,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r["identity"],dict(r["values"])) is not True for r in rows):raise PermissionError("Update denied")
    return version_batch_apply(session,model,rows,allowed=allowed,version=version,maximum=maximum)

def version_batch_transaction(db,model,entries,**options):
    with db.transaction() as session:return version_batch_apply(session,model,entries,**options)

def version_update_status(session,model,identity,expected,*,version="version"):
    if type(expected) is not int or expected<0:raise ValueError("Invalid version")
    current=version_read(session,model,identity,version=version)
    return {"exists":current is not None,"matches":current==expected,"current":current}

def version_update_etag(version):
    if type(version) is not int or not 0<=version<2**63:raise ValueError("Invalid version")
    return '"v'+str(version)+'"'
