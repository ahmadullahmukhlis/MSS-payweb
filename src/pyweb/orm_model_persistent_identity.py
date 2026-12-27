from sqlalchemy import inspect

def persistent_identity(instance,*,allow_detached=False):
    if type(allow_detached) is not bool:raise ValueError("Invalid identity policy")
    state=inspect(instance)
    if not (state.persistent or (allow_detached and state.detached)) or state.identity is None:raise ValueError("Persistent attached instance required")
    return tuple(state.identity)

def same_identity(left,right,*,allow_detached=False,same_session=False):
    if type(allow_detached) is not bool or type(same_session) is not bool:raise ValueError("Invalid identity policy")
    a,b=inspect(left),inspect(right)
    valid=lambda s:s.persistent or (allow_detached and s.detached)
    return bool(valid(a) and valid(b) and a.identity_key is not None and a.mapper is b.mapper and a.identity_key==b.identity_key and (not same_session or (a.session is not None and a.session is b.session)))

def identity_columns(instance):
    state=inspect(instance)
    return tuple(state.mapper.get_property_by_column(c).key for c in state.mapper.primary_key)

def identity_mapping(instance,*,allow_detached=False):
    return dict(zip(identity_columns(instance),persistent_identity(instance,allow_detached=allow_detached),strict=True))

def identity_model(instance,*,allow_detached=False):
    persistent_identity(instance,allow_detached=allow_detached)
    return inspect(instance).mapper.class_

def identity_require_session(instance,session):
    persistent_identity(instance)
    if inspect(instance).session is not session: raise ValueError("Session mismatch")
    return instance

def identity_reload(instance,session,*,allow_detached=False):
    model=identity_model(instance,allow_detached=allow_detached)
    state=inspect(instance)
    if state.session is not None and state.session is not session: raise ValueError("Session mismatch")
    return session.get(model,persistent_identity(instance,allow_detached=allow_detached),identity_token=state.identity_token)

def identity_inventory(instances,*,allow_detached=False,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError("Invalid budget")
    rows=tuple(islice(instances,maximum+1))
    if len(rows)>maximum: raise ValueError("Identity inventory exceeded")
    return tuple((identity_model(row,allow_detached=allow_detached),persistent_identity(row,allow_detached=allow_detached),inspect(row).identity_token) for row in rows)

def identity_require_distinct(instances,**options):
    rows=identity_inventory(instances,**options)
    if len(set(rows))!=len(rows): raise ValueError("Duplicate identity")
    return rows

def identity_group_models(instances,**options):
    result={}
    for model,key,token in identity_inventory(instances,**options): result.setdefault(model,[]).append((key,token))
    return {k:tuple(v) for k,v in result.items()}

def identity_matches_mapping(instance,expected,*,allow_detached=False):
    return isinstance(expected,dict) and identity_mapping(instance,allow_detached=allow_detached)==expected

def identity_session_report(instances,session):
    from itertools import islice
    rows=tuple(islice(instances,1001))
    if len(rows)>1000: raise ValueError("Too many instances")
    return {"count":len(rows),"attached":sum(inspect(v).persistent and inspect(v).session is session for v in rows),"detached":sum(inspect(v).detached for v in rows)}


def identity_state_counts(instances,session,*,maximum=1000):
    """Distinguish persistent, detached, pending, deleted and transient instances."""
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000:
        raise ValueError("Invalid inventory budget")
    rows=tuple(islice(instances,maximum+1))
    if len(rows)>maximum:raise ValueError("Identity inventory exceeded")
    counts=dict.fromkeys(("attached","other_session","detached","pending","deleted","transient"),0)
    for instance in rows:
        state=inspect(instance)
        kind=("attached" if state.session is session else "other_session") if state.persistent else (
            "detached" if state.detached else "pending" if state.pending else
            "deleted" if state.deleted else "transient")
        counts[kind]+=1
    return counts


async def identity_reload_async(instance,session,*,allow_detached=False,populate_existing=False):
    """Fetch the same mapped identity using the caller's AsyncSession."""
    from sqlalchemy.ext.asyncio import AsyncSession
    if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
    if type(populate_existing) is not bool:raise ValueError("Invalid refresh policy")
    model=identity_model(instance,allow_detached=allow_detached)
    state=inspect(instance)
    if state.session is not None and state.session is not session.sync_session:
        raise ValueError("Session mismatch")
    return await session.get(model,persistent_identity(instance,allow_detached=allow_detached),
                             identity_token=state.identity_token,populate_existing=populate_existing)


async def identity_reload_many_async(instances,session,*,allow_detached=False,populate_existing=False,maximum=100):
    """Validate all identities and ownership before loading any instance."""
    from itertools import islice
    from sqlalchemy.ext.asyncio import AsyncSession
    if not isinstance(session,AsyncSession):raise TypeError("Expected AsyncSession")
    if type(allow_detached) is not bool or type(populate_existing) is not bool or type(maximum) is not int or not 1<=maximum<=1000:
        raise ValueError("Invalid reload policy")
    rows=tuple(islice(instances,maximum+1))
    if len(rows)>maximum:raise ValueError("Reload budget exceeded")
    identities=identity_require_distinct(rows,allow_detached=allow_detached,maximum=maximum)
    if any(inspect(row).session not in (None,session.sync_session) for row in rows):
        raise ValueError("Session mismatch")
    result=[]
    for model,key,token in identities:
        result.append(await session.get(model,key,identity_token=token,populate_existing=populate_existing))
    return tuple(result)
