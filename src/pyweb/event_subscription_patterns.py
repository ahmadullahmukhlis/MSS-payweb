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
