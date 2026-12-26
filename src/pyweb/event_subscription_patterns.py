import re
def matches_subscription(pattern,event):
    if not isinstance(pattern,str) or not isinstance(event,str) or len(pattern)>256 or len(event)>256: raise ValueError("Invalid event pattern")
    parts=pattern.split(".")
    names=event.split(".")
    if any(not re.fullmatch(r"[A-Za-z0-9_-]+",p) for p in names): raise ValueError("Invalid event name")
    if any(p!="*" and not re.fullmatch(r"[A-Za-z0-9_-]+",p) for p in parts): raise ValueError("Invalid subscription")
    return len(parts)==len(names) and all(p=="*" or p==n for p,n in zip(parts,names))


def matching_subscriptions(patterns,event):
    """Return matching unique patterns in registration order."""
    from itertools import islice
    if isinstance(patterns,(str,bytes)):raise ValueError("Expected pattern inventory")
    items=tuple(islice(patterns,257))
    if len(items)>256:raise ValueError("Too many subscription patterns")
    matches=[]
    for pattern in items:
        if matches_subscription(pattern,event) and pattern not in matches:matches.append(pattern)
    if not items:matches_subscription("*",event)
    return tuple(matches)


def subscription_inventory(patterns):
    from itertools import islice
    if isinstance(patterns,(str,bytes)): raise ValueError('Expected patterns')
    rows=tuple(islice(patterns,257))
    if len(rows)>256 or len(set(rows))!=len(rows): raise ValueError('Invalid patterns')
    for p in rows: matches_subscription(p,'event')
    return rows


def subscription_specificity(pattern):
    matches_subscription(pattern,'event')
    return sum(v!='*' for v in pattern.split('.'))


def ordered_subscriptions(patterns,event):
    rows=matching_subscriptions(subscription_inventory(patterns),event)
    return tuple(sorted(rows,key=lambda p:-subscription_specificity(p)))


def best_subscription(patterns,event):
    rows=ordered_subscriptions(patterns,event)
    return rows[0] if rows else None


def subscription_covers(broad,narrow):
    matches_subscription(broad,'event');matches_subscription(narrow,'event')
    a,b=broad.split('.'),narrow.split('.')
    return len(a)==len(b) and all(x=='*' or x==y for x,y in zip(a,b))


def subscription_overlap(left,right):
    matches_subscription(left,'event');matches_subscription(right,'event')
    a,b=left.split('.'),right.split('.')
    return len(a)==len(b) and all(x=='*' or y=='*' or x==y for x,y in zip(a,b))


def subscription_redundancies(patterns):
    rows=subscription_inventory(patterns)
    return tuple(p for p in rows if any(q!=p and subscription_covers(q,p) for q in rows))


def subscription_changes(before,after):
    a,b=map(subscription_inventory,(before,after))
    return {'added':tuple(v for v in b if v not in a),'removed':tuple(v for v in a if v not in b)}


def subscription_route(registry,event):
    if not isinstance(registry,dict) or any(not callable(v) for v in registry.values()): raise ValueError('Invalid registry')
    return tuple((p,registry[p]) for p in ordered_subscriptions(registry,event))


def dispatch_matching(registry,event,payload):
    from .orm_tools import sync_call
    return tuple((p,sync_call(handler,payload)) for p,handler in subscription_route(registry,event))

def subscription_intersection(left,right):
    matches_subscription(left,"event");matches_subscription(right,"event")
    if not subscription_overlap(left,right): return None
    return ".".join(y if x=="*" else x for x,y in zip(left.split("."),right.split(".")))

def subscription_minimize(patterns):
    rows=subscription_inventory(patterns)
    redundant=set(subscription_redundancies(rows))
    return tuple(p for p in rows if p not in redundant)

def subscription_unmatched(patterns,events):
    from itertools import islice
    rows=subscription_inventory(patterns)
    if isinstance(events,(str,bytes)): raise ValueError("Expected events")
    events=tuple(islice(events,1001))
    if len(events)>1000: raise ValueError("Event budget exceeded")
    return tuple(dict.fromkeys(e for e in events if not matching_subscriptions(rows,e)))

def subscription_coverage(patterns,events):
    from itertools import islice
    rows=subscription_inventory(patterns)
    if isinstance(events,(str,bytes)): raise ValueError("Expected events")
    events=tuple(islice(events,1001))
    if len(events)>1000: raise ValueError("Event budget exceeded")
    return {event:ordered_subscriptions(rows,event) for event in events}

def subscription_conflicts(patterns):
    rows=subscription_inventory(patterns)
    return tuple((a,b) for i,a in enumerate(rows) for b in rows[i+1:] if subscription_overlap(a,b) and subscription_specificity(a)==subscription_specificity(b))

def subscription_registry_merge(left,right):
    if not isinstance(left,dict) or not isinstance(right,dict) or left.keys()&right.keys(): raise ValueError("Invalid registries")
    rows={**left,**right}
    subscription_route(rows,"event")
    return rows

def subscription_registry_select(registry,patterns):
    subscription_route(registry,"event")
    rows=subscription_inventory(patterns)
    return {p:registry[p] for p in rows}

def subscription_dispatch_plan(registry,event):
    return tuple({"pattern":p,"specificity":subscription_specificity(p)} for p,_ in subscription_route(registry,event))

def dispatch_authorized(registry,event,payload,*,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize): raise PermissionError("Authorization required")
    rows=subscription_route(registry,event)
    if any(sync_call(authorize,actor,event,p) is not True for p,_ in rows): raise PermissionError("Subscription denied")
    return tuple((p,sync_call(h,payload)) for p,h in rows)

def dispatch_first_matching(registry,event,payload):
    from .orm_tools import sync_call
    rows=subscription_route(registry,event)
    return (rows[0][0],sync_call(rows[0][1],payload)) if rows else None

def subscription_require_match(patterns,event):
    rows=ordered_subscriptions(patterns,event)
    if not rows: raise LookupError('No subscription')
    return rows

def subscription_require_unique_best(patterns,event):
    rows=subscription_require_match(patterns,event)
    if len(rows)>1 and subscription_specificity(rows[0])==subscription_specificity(rows[1]): raise ValueError('Ambiguous subscription')
    return rows[0]

def subscription_require_coverage(patterns,events):
    rows=subscription_coverage(patterns,events)
    if any(not v for v in rows.values()): raise LookupError('Uncovered event')
    return rows

def subscription_dispatch_isolated(registry,event,payload):
    from copy import deepcopy
    from .orm_tools import sync_call
    out=[]
    for pattern,handler in subscription_route(registry,event):
        try: result=sync_call(handler,deepcopy(payload))
        except Exception as exc: out.append({'pattern':pattern,'ok':False,'error_type':type(exc).__name__})
        else: out.append({'pattern':pattern,'ok':True,'result':result})
    return tuple(out)

def subscription_delivery_failures(report):
    return tuple(v['pattern'] for v in report if v['ok'] is False)

def subscription_delivery_successes(report):
    return tuple(v['pattern'] for v in report if v['ok'] is True)

def subscription_delivery_report(report):
    return {'count':len(report),'failed':subscription_delivery_failures(report),'successful':subscription_delivery_successes(report)}

def subscription_dispatch_unique(registry,event,payload):
    from copy import deepcopy
    from .orm_tools import sync_call
    subscription_route(registry,event);pattern=subscription_require_unique_best(registry,event)
    return pattern,sync_call(registry[pattern],deepcopy(payload))

def subscription_dispatch_isolated_authorized(registry,event,payload,*,actor,authorize):
    from .orm_tools import sync_call
    rows=subscription_route(registry,event)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,event,p) is not True for p,_ in rows): raise PermissionError('Delivery denied')
    return subscription_dispatch_isolated(dict(rows),event,payload)

def subscription_require_delivery(report):
    summary=subscription_delivery_report(report)
    if not summary['count'] or summary['failed']: raise RuntimeError('Subscription delivery incomplete')
    return summary

def subscription_delivery_index(report):
    if not isinstance(report,(list,tuple)) or len(report)>256:raise ValueError('Invalid report')
    rows={}
    for v in report:
        if not isinstance(v,dict) or type(v.get('ok')) is not bool or v.get('pattern') in rows:raise ValueError('Invalid outcome')
        matches_subscription(v['pattern'],'event');rows[v['pattern']]=dict(v)
    return rows

def subscription_delivery_merge(before,retried):
    a,b=map(subscription_delivery_index,(before,retried))
    if any(k not in a or a[k]['ok'] for k in b):raise ValueError('Invalid retry')
    return tuple(b.get(k,v) for k,v in a.items())

def subscription_retry_plan(registry,event,report,*,maximum=256):
    if type(maximum) is not int or not 0<=maximum<=256:raise ValueError('Invalid budget')
    rows=subscription_delivery_index(report);routes=dict(subscription_route(registry,event))
    if rows.keys()!=routes.keys():raise ValueError('Route inventory mismatch')
    failed=tuple(k for k,v in rows.items() if not v['ok'])
    if len(failed)>maximum:raise ValueError('Retry budget exceeded')
    return {k:routes[k] for k in failed}

def subscription_retry_failed(registry,event,payload,report,*,actor,authorize,maximum=256):
    from .orm_tools import sync_call
    plan=subscription_retry_plan(registry,event,report,maximum=maximum)
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,event,k) is not True for k in plan):raise PermissionError('Retry denied')
    return subscription_delivery_merge(report,subscription_dispatch_isolated(plan,event,payload))

def subscription_delivery_progress(before,retried):
    merged=subscription_delivery_merge(before,retried)
    return {'recovered':tuple(k for k in subscription_delivery_failures(before) if k in subscription_delivery_successes(merged)),'remaining':subscription_delivery_failures(merged)}

def subscription_delivery_require_patterns(report,patterns):
    rows=subscription_delivery_index(report)
    if set(subscription_inventory(patterns))!=rows.keys():raise ValueError('Delivery inventory mismatch')
    return rows

def subscription_delivery_ratio(report):
    from fractions import Fraction
    rows=subscription_delivery_index(report)
    return Fraction(sum(v['ok'] for v in rows.values()),len(rows)) if rows else None

def subscription_delivery_require_ratio(report,minimum):
    if type(minimum) not in (int,float) or not 0<=minimum<=1:raise ValueError('Invalid ratio')
    ratio=subscription_delivery_ratio(report)
    if ratio is None or ratio<minimum:raise RuntimeError('Delivery ratio too low')
    return report

def subscription_delivery_safe_document(report):
    return tuple({'pattern':k,'ok':v['ok'],**({'error_type':v.get('error_type')} if not v['ok'] else {})} for k,v in subscription_delivery_index(report).items())

def subscription_delivery_digest(report):
    import hashlib,json
    return hashlib.sha256(json.dumps(subscription_delivery_safe_document(report),sort_keys=True).encode()).hexdigest()


async def async_subscription_dispatch_isolated(registry,event,payload,*,actor,authorize):
    """Authorize every matching route before invoking isolated async handlers."""
    from copy import deepcopy
    from inspect import isawaitable
    rows=subscription_route(registry,event)
    if actor is None or not callable(authorize):
        raise PermissionError("Delivery denied")
    for pattern,_ in rows:
        allowed=authorize(actor,event,pattern)
        if isawaitable(allowed):allowed=await allowed
        if allowed is not True:raise PermissionError("Delivery denied")
    report=[]
    for pattern,handler in rows:
        try:
            result=handler(deepcopy(payload))
            if isawaitable(result):result=await result
        except Exception as exc:
            report.append({"pattern":pattern,"ok":False,"error_type":type(exc).__name__})
        else:
            report.append({"pattern":pattern,"ok":True,"result":result})
    return tuple(report)


async def async_subscription_retry_failed(registry,event,payload,report,*,actor,authorize,maximum=256):
    plan=subscription_retry_plan(registry,event,report,maximum=maximum)
    retried=await async_subscription_dispatch_isolated(plan,event,payload,actor=actor,authorize=authorize)
    return subscription_delivery_merge(report,retried)
