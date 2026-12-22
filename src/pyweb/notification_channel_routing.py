from collections.abc import Mapping

def resolve_channels(requested, available, *, disabled=()):
    if isinstance(requested,(str,bytes)) or isinstance(disabled,(str,bytes)) or not isinstance(available,Mapping):
        raise TypeError("Invalid channel configuration")
    from itertools import islice
    requested=tuple(islice(requested,101))
    disabled=tuple(islice(disabled,101))
    if len(requested)>100 or len(disabled)>100 or any(not isinstance(name,str) for name in disabled):raise ValueError('Invalid channel inventory')
    excluded=set(disabled)
    result=[]
    for name in requested:
        if not isinstance(name,str) or name not in available or not callable(available[name]):
            raise ValueError("Unknown notification channel")
        if name not in excluded and name not in result:
            result.append(name)
    return tuple(result)


def channel_registry(available):
    if not isinstance(available,Mapping) or len(available)>32 or any(not isinstance(k,str) or not 1<=len(k)<=80 or not callable(v) for k,v in available.items()): raise ValueError('Invalid registry')
    return dict(available)


def channel_preferences(requested,available,*,disabled=(),required=()):
    rows=resolve_channels(requested,channel_registry(available),disabled=disabled)
    if not isinstance(required,(list,tuple)) or not set(required)<=set(rows): raise ValueError('Required channel unavailable')
    return rows


def channel_registry_subset(available,names):
    rows=channel_registry(available);names=resolve_channels(names,rows)
    return {k:rows[k] for k in names}


def channel_registry_merge(*registries):
    if not 1<=len(registries)<=32: raise ValueError('Invalid registry count')
    result={}
    for registry in registries:
        rows=channel_registry(registry)
        if rows.keys()&result.keys(): raise ValueError('Duplicate channel')
        result.update(rows)
    return channel_registry(result)


def channel_policy_selection(requested,available,*,actor,recipient,authorize,disabled=()):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize): raise PermissionError('Delivery denied')
    rows=resolve_channels(requested,channel_registry(available),disabled=disabled)
    if any(sync_call(authorize,actor,recipient,k) is not True for k in rows): raise PermissionError('Delivery denied')
    return rows


def channel_delivery_plan(requested,available,*,disabled=()):
    from itertools import islice
    if isinstance(requested,(str,bytes)): raise ValueError('Expected channels')
    rows=tuple(islice(requested,101));selected=resolve_channels(rows,channel_registry(available),disabled=disabled)
    return {'selected':selected,'excluded':tuple(k for k in dict.fromkeys(rows) if k not in selected)}


def channel_registry_changes(before,after):
    a,b=map(channel_registry,(before,after))
    return {'added':tuple(k for k in b if k not in a),'removed':tuple(k for k in a if k not in b),'changed':tuple(k for k in a if k in b and a[k] is not b[k])}


def channel_fallback(requested,available,*,disabled=()):
    rows=resolve_channels(requested,channel_registry(available),disabled=disabled)
    return rows[0] if rows else None


def channel_dispatch_authorized(requested,available,recipient,message,*,actor,authorize,disabled=()):
    from .notification_delivery_fanout import fanout
    rows=channel_registry(available);selected=channel_policy_selection(requested,rows,actor=actor,recipient=recipient,authorize=authorize,disabled=disabled)
    return fanout(rows,recipient,message,selected=selected)


def channel_routing_rule(available,*,disabled=()):
    rows=channel_registry(available);excluded=tuple(disabled)
    resolve_channels((),rows,disabled=excluded)
    return lambda requested:resolve_channels(requested,rows,disabled=excluded)

def channel_names(available):
    return tuple(channel_registry(available))

def channel_missing(requested,available):
    from itertools import islice
    rows=channel_registry(available)
    if isinstance(requested,(str,bytes)): raise ValueError("Expected channels")
    names=tuple(islice(requested,101))
    if len(names)>100 or any(not isinstance(v,str) for v in names): raise ValueError("Invalid channels")
    return tuple(dict.fromkeys(v for v in names if v not in rows))

def channel_enabled(available,*,disabled=()):
    rows=channel_registry(available)
    return resolve_channels(rows,rows,disabled=disabled)

def channel_require(requested,available,*,disabled=()):
    selected=resolve_channels(requested,available,disabled=disabled)
    if not selected: raise ValueError("No eligible channel")
    return selected

def channel_policy_report(requested,available,*,disabled=()):
    plan=channel_delivery_plan(requested,available,disabled=disabled)
    return {**plan,"ready":bool(plan["selected"])}

def channel_priority(requested,available,priority,*,disabled=()):
    selected=resolve_channels(requested,available,disabled=disabled)
    preferred=resolve_channels(priority,available)
    return tuple(k for k in preferred if k in selected)+tuple(k for k in selected if k not in preferred)

def channel_registry_replace(available,name,handler):
    rows=channel_registry(available)
    if name not in rows or not callable(handler): raise ValueError("Invalid replacement")
    return {**rows,name:handler}

def channel_authorized_plan(requested,available,*,actor,recipient,authorize,disabled=()):
    from itertools import islice
    if isinstance(requested,(str,bytes)): raise ValueError("Expected channels")
    rows=tuple(islice(requested,101))
    selected=channel_policy_selection(rows,available,actor=actor,recipient=recipient,authorize=authorize,disabled=disabled)
    return {"selected":selected,"excluded":tuple(k for k in dict.fromkeys(rows) if k not in selected)}

def channel_dispatch_first(requested,available,recipient,message,*,actor,authorize,disabled=()):
    from .orm_tools import sync_call
    rows=channel_registry(available)
    selected=channel_policy_selection(requested,rows,actor=actor,recipient=recipient,authorize=authorize,disabled=disabled)
    for name in selected:
        result=sync_call(rows[name],recipient,message)
        if type(result) is not bool: raise TypeError("Fallback handler must return boolean")
        if result: return name
    return None

def channel_registry_report(available):
    rows=channel_registry(available)
    return {"count":len(rows),"names":tuple(rows)}

def channel_fallback_policy(requested,available,*,disabled=(),maximum=3):
    if type(maximum) is not int or not 1<=maximum<=32:raise ValueError('Invalid attempts')
    return {'channels':resolve_channels(requested,channel_registry(available),disabled=disabled),'maximum':maximum}

def channel_fallback_execute(available,policy,recipient,message,*,actor,authorize):
    from .orm_tools import sync_call
    rows=channel_registry(available);p=channel_fallback_policy(policy['channels'],rows,maximum=policy['maximum'])
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,recipient,k) is not True for k in p['channels']):raise PermissionError('Delivery denied')
    out=[]
    for k in p['channels'][:p['maximum']]:
        try:result=sync_call(rows[k],recipient,message)
        except Exception as exc:out.append({'channel':k,'ok':False,'error_type':type(exc).__name__});continue
        if type(result) is not bool:raise TypeError('Expected boolean delivery result')
        out.append({'channel':k,'ok':result})
        if result:break
    return tuple(out)

def channel_fallback_outcomes(outcomes):
    if not isinstance(outcomes,(list,tuple)) or len(outcomes)>32 or any(not isinstance(v,dict) or not isinstance(v.get('channel'),str) or type(v.get('ok')) is not bool for v in outcomes):raise ValueError('Invalid outcomes')
    if len({v['channel'] for v in outcomes})!=len(outcomes) or any(v['ok'] for v in outcomes[:-1]):raise ValueError('Invalid fallback history')
    return tuple(dict(v) for v in outcomes)

def channel_fallback_report(outcomes):
    rows=channel_fallback_outcomes(outcomes)
    return {'attempted':len(rows),'delivered':bool(rows and rows[-1]['ok']),'channel':rows[-1]['channel'] if rows and rows[-1]['ok'] else None}

def channel_fallback_require(outcomes):
    row=channel_fallback_report(outcomes)
    if not row['delivered']:raise RuntimeError('Delivery failed')
    return row

def channel_fallback_pending(policy,outcomes):
    rows=channel_fallback_outcomes(outcomes);names=tuple(policy['channels'])
    if tuple(v['channel'] for v in rows)!=names[:len(rows)]:raise ValueError('History mismatch')
    return () if rows and rows[-1]['ok'] else names[len(rows):policy['maximum']]

def channel_fallback_resume(available,policy,outcomes,recipient,message,*,actor,authorize):
    rows=channel_fallback_outcomes(outcomes);pending=channel_fallback_pending(policy,rows)
    if not pending:return rows
    next_policy=channel_fallback_policy(pending,available,maximum=len(pending))
    return (*rows,*channel_fallback_execute(available,next_policy,recipient,message,actor=actor,authorize=authorize))

def channel_fallback_remaining(policy,outcomes):
    return len(channel_fallback_pending(policy,outcomes))

def channel_fallback_digest(policy):
    import hashlib,json
    return hashlib.sha256(json.dumps(policy,sort_keys=True).encode()).hexdigest()

def channel_fallback_verified(available,policy,digest,recipient,message,**options):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(channel_fallback_digest(policy),digest):raise ValueError('Policy mismatch')
    return channel_fallback_execute(available,policy,recipient,message,**options)
