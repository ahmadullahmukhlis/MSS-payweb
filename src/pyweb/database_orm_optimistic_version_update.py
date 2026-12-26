from sqlalchemy import update,inspect,Integer
def versioned_update(session,model,identity,expected,values,*,allowed,version="version"):
    mapper=inspect(model)
    if len(mapper.primary_key)!=1 or version not in mapper.column_attrs:raise ValueError("Single key and mapped version required")
    version_columns=mapper.column_attrs[version].columns
    if len(version_columns)!=1 or not isinstance(version_columns[0].type,Integer) or version_columns[0].primary_key:raise ValueError("Invalid version column")
    pk=mapper.primary_key[0]
    pk_name=mapper.get_property_by_column(pk).key
    if identity is None or type(expected) is not int or not 0<=expected<2**63-1 or not isinstance(values,dict) or not values or not set(values)<=set(allowed) or set(values)&{pk_name,version} or not set(values)<=set(mapper.column_attrs.keys()):raise ValueError("Invalid update")
    stmt=update(model).where(pk==identity,getattr(model,version)==expected).values(**values,**{version:expected+1})
    return session.execute(stmt).rowcount==1

class VersionConflict(RuntimeError):
    """The record was missing or its version changed."""

def version_contract(model,allowed,version="version"):
    mapper=inspect(model)
    if len(mapper.primary_key)!=1 or version not in mapper.column_attrs:
        raise ValueError("Single primary key and version column required")
    version_columns=mapper.column_attrs[version].columns
    if len(version_columns)!=1 or not isinstance(version_columns[0].type,Integer) or version_columns[0].primary_key:raise ValueError("Invalid version column")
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
    from copy import deepcopy
    return {"identity":deepcopy(identity),"expected":expected,"values":deepcopy(values)}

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
    from copy import deepcopy
    rows=version_batch_plan(model,entries,allowed=allowed,version=version,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,deepcopy(r["identity"]),deepcopy(r["values"])) is not True for r in rows):raise PermissionError("Update denied")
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

def parse_version_etag(value):
    import re
    if not isinstance(value,str) or not (match:=re.fullmatch(r'"v(0|[1-9][0-9]{0,18})"',value)): raise ValueError('Invalid version tag')
    version=int(match[1]);version_update_etag(version)
    return version

def version_if_match(values):
    from itertools import islice
    if isinstance(values,(str,bytes)): raise ValueError('Expected header collection')
    rows=tuple(islice(values,2))
    if len(rows)!=1: raise ValueError('Exactly one If-Match required')
    return parse_version_etag(rows[0])

def version_current_etag(session,model,identity,*,version='version'):
    current=version_read(session,model,identity,version=version)
    if current is None: raise LookupError('Record missing')
    return version_update_etag(current)

def version_require_match(session,model,identity,tag,*,version='version'):
    expected=parse_version_etag(tag)
    if version_read(session,model,identity,version=version)!=expected: raise VersionConflict('Version mismatch')
    return expected

def version_update_if_match(session,model,identity,tag,values,*,allowed,version='version'):
    expected=parse_version_etag(tag)
    return version_update_etag(version_update_required(session,model,identity,expected,values,allowed=allowed,version=version))

def version_http_precondition(values):
    from fastapi import HTTPException
    from itertools import islice
    if isinstance(values,(str,bytes)): raise HTTPException(400,'Invalid If-Match')
    rows=tuple(islice(values,2))
    if not rows: raise HTTPException(428,'If-Match required')
    try: return version_if_match(rows)
    except ValueError: raise HTTPException(400,'Invalid If-Match') from None

def version_http_update(session,model,identity,headers,values,*,allowed,version='version'):
    from fastapi import HTTPException
    expected=version_http_precondition(headers)
    try: return version_update_etag(version_update_required(session,model,identity,expected,values,allowed=allowed,version=version))
    except VersionConflict: raise HTTPException(412,'Precondition failed') from None

def version_response_tag(response,version):
    response.headers['ETag']=version_update_etag(version)
    return response

def version_batch_tags(results):
    if not isinstance(results,(list,tuple)) or len(results)>500: raise ValueError('Invalid results')
    rows={}
    for identity,version in results:
        if identity in rows: raise ValueError('Duplicate identity')
        rows[identity]=version_update_etag(version)
    return rows

def version_batch_if_match(session,model,entries,*,allowed,version='version',maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=500: raise ValueError('Invalid batch limit')
    rows=tuple(islice(entries,maximum+1))
    if len(rows)>maximum or any(not isinstance(v,dict) or set(v)!={'identity','etag','values'} for v in rows): raise ValueError('Invalid batch')
    plan=({'identity':v['identity'],'expected':parse_version_etag(v['etag']),'values':v['values']} for v in rows)
    return version_batch_tags(version_batch_apply(session,model,plan,allowed=allowed,version=version,maximum=maximum))
