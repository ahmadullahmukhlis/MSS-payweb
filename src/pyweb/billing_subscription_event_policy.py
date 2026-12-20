from dataclasses import dataclass

@dataclass(frozen=True)
class SubscriptionEvent:
    subscription:str
    revision:int
    status:str

def apply_event(current,incoming):
    if not isinstance(incoming,SubscriptionEvent) or not incoming.subscription or type(incoming.revision) is not int or incoming.revision<0 or incoming.status not in {"trialing","active","past_due","unpaid","cancelled","incomplete","paused"}:
        raise ValueError("Invalid subscription event")
    if current is None:return incoming
    if current.subscription!=incoming.subscription:raise ValueError("Subscription mismatch")
    if incoming.revision<current.revision:return current
    if incoming.revision==current.revision:
        if incoming!=current:raise ValueError("Conflicting subscription revision")
        return current
    return incoming

def validate_event(event):
    import re
    if not isinstance(event,SubscriptionEvent) or not isinstance(event.subscription,str) or not re.fullmatch(r"sub_[A-Za-z0-9]{1,200}",event.subscription):raise ValueError("Invalid subscription identity")
    apply_event(None,event)
    return event

def event_decision(current,incoming):
    incoming=validate_event(incoming)
    if current is None:return "created"
    validate_event(current)
    result=apply_event(current,incoming)
    if incoming.revision<current.revision:return "stale"
    if incoming.revision==current.revision:return "duplicate"
    return "advanced"

def decode_event(row):
    if not isinstance(row,dict) or set(row)!={"subscription","revision","status"}:raise ValueError("Invalid event record")
    return validate_event(SubscriptionEvent(**row))

def encode_event(event):
    validate_event(event)
    return {"subscription":event.subscription,"revision":event.revision,"status":event.status}

def replay_events(events,*,current=None,max_events=1000):
    from itertools import islice
    if type(max_events) is not int or not 1<=max_events<=10000:raise ValueError("Invalid replay limit")
    rows=tuple(islice(events,max_events+1))
    if len(rows)>max_events:raise ValueError("Replay limit exceeded")
    if current is not None:validate_event(current)
    decisions=[]
    for incoming in rows:
        decision=event_decision(current,incoming)
        current=apply_event(current,incoming);decisions.append(decision)
    return {"current":current,"decisions":tuple(decisions)}

def replay_report(events,**options):
    from collections import Counter
    result=replay_events(events,**options)
    return {"counts":dict(Counter(result["decisions"])),"current":encode_event(result["current"]) if result["current"] else None}

def revision_gaps(events,*,max_events=1000):
    from itertools import islice
    if type(max_events) is not int or not 1<=max_events<=10000:raise ValueError("Invalid replay limit")
    rows=tuple(islice(events,max_events+1))
    if len(rows)>max_events:raise ValueError("Replay limit exceeded")
    replay_events(rows,max_events=max_events)
    revisions=sorted({e.revision for e in rows})
    return tuple((a+1,b-1) for a,b in zip(revisions,revisions[1:]) if b>a+1)

def require_contiguous(events,*,max_events=1000):
    from itertools import islice
    if type(max_events) is not int or not 1<=max_events<=10000:raise ValueError("Invalid replay limit")
    rows=tuple(islice(events,max_events+1))
    if revision_gaps(rows,max_events=max_events):raise ValueError("Revision gaps")
    return rows

def replay_subscriptions(events,*,max_events=1000):
    from itertools import islice
    if type(max_events) is not int or not 1<=max_events<=10000:raise ValueError("Invalid replay limit")
    rows=tuple(islice(events,max_events+1))
    if len(rows)>max_events:raise ValueError("Replay limit exceeded")
    states={}
    for e in rows:
        validate_event(e);old=states.get(e.subscription);states[e.subscription]=apply_event(old,e)
    return states

def state_changes(previous,current):
    for rows in (previous,current):
        for k,v in rows.items():
            if validate_event(v).subscription!=k:raise ValueError("Identity mismatch")
    return {"added":tuple(sorted(current.keys()-previous.keys())),"removed":tuple(sorted(previous.keys()-current.keys())),"changed":tuple(sorted(k for k in previous.keys()&current.keys() if previous[k]!=current[k]))}
