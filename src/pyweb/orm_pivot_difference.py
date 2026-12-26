def pivot_difference(current,requested):
    from itertools import islice
    def identities(values):
        if isinstance(values,(str,bytes)):raise ValueError("Expected identity inventory")
        rows=tuple(islice(values,10001))
        if len(rows)>10000:raise ValueError("Too many identities")
        return set(rows)
    current=identities(current)
    requested=identities(requested)
    if None in current or None in requested: raise ValueError("Null identity")
    return {"attach":frozenset(requested-current),"detach":frozenset(current-requested),"keep":frozenset(current&requested)}


def pivot_sync_plan(current,requested):
    row=pivot_difference(current,requested)
    return {k:tuple(sorted(v,key=lambda x:(type(x).__name__,repr(x)))) for k,v in row.items()}


def pivot_add_plan(current,requested):
    from itertools import islice
    if isinstance(current,(str,bytes)) or isinstance(requested,(str,bytes)):raise ValueError("Expected identity inventory")
    rows=tuple(islice(current,10001));new=tuple(islice(requested,10001))
    if len(rows)>10000 or len(new)>10000: raise ValueError('Identity budget exceeded')
    return pivot_sync_plan(rows,[*rows,*new])


def pivot_remove_plan(current,removed):
    from itertools import islice
    if isinstance(current,(str,bytes)) or isinstance(removed,(str,bytes)):raise ValueError("Expected identity inventory")
    rows=tuple(islice(current,10001));drop=tuple(islice(removed,10001))
    if None in rows or None in drop:raise ValueError("Null identity")
    if len(rows)>10000 or len(drop)>10000: raise ValueError('Identity budget exceeded')
    return pivot_sync_plan(rows,[v for v in rows if v not in set(drop)])


def pivot_toggle_plan(current,requested):
    from itertools import islice
    if isinstance(current,(str,bytes)) or isinstance(requested,(str,bytes)):raise ValueError("Expected identity inventory")
    rows=tuple(islice(current,10001));values=tuple(islice(requested,10001))
    if None in rows or None in values:raise ValueError("Null identity")
    if len(rows)>10000 or len(values)>10000: raise ValueError('Identity budget exceeded')
    return pivot_sync_plan(rows,set(rows)^set(values))


def pivot_plan_counts(plan):
    if not isinstance(plan,dict) or set(plan)!={'attach','detach','keep'}: raise ValueError('Invalid plan')
    return {k:len(v) for k,v in plan.items()}


def pivot_no_changes(current,requested):
    row=pivot_difference(current,requested)
    return not (row['attach'] or row['detach'])


def pivot_authorized_plan(current,requested,*,actor,authorize):
    from .orm_tools import sync_call
    row=pivot_sync_plan(current,requested)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,action,key) is not True for action in ('attach','detach') for key in row[action]): raise PermissionError('Pivot change denied')
    return row


def pivot_apply_plan(plan,attach,detach):
    from .orm_tools import sync_call
    pivot_plan_counts(plan)
    if not callable(attach) or not callable(detach): raise TypeError('Expected callbacks')
    for k in plan['detach']: sync_call(detach,k)
    for k in plan['attach']: sync_call(attach,k)
    return pivot_plan_counts(plan)


def pivot_sync_transaction(db,current,requested,*,actor,authorize,attach,detach):
    from .orm_tools import sync_call
    row=pivot_authorized_plan(current,requested,actor=actor,authorize=authorize)
    with db.transaction() as session: return pivot_apply_plan(row,lambda k:sync_call(attach,session,k),lambda k:sync_call(detach,session,k))


def pivot_attributes_delta(current,requested):
    if not isinstance(current,dict) or not isinstance(requested,dict) or len(current)>10000 or len(requested)>10000 or any(not isinstance(v,dict) for v in (*current.values(),*requested.values())): raise ValueError('Invalid pivot attributes')
    row=pivot_sync_plan(current,requested)
    return {**row,'update':{k:dict(requested[k]) for k in row['keep'] if requested[k]!=current[k]}}
