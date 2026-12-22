"""Opt-in channel selection before dispatch; no implicit recipient consent."""
from dataclasses import dataclass
from .notification_delivery_fanout import fanout

@dataclass(frozen=True)
class DeliveryPlan:
    selected: tuple
    suppressed: tuple

def plan_delivery(requested, preferences, channels, *, mandatory=()):
    if len(channels)>32 or any(not isinstance(k,str) or not k or not callable(v) for k,v in channels.items()):
        raise ValueError("Invalid channels")
    if not isinstance(requested,(tuple,list)) or len(requested)>32:
        raise ValueError("Invalid requested channels")
    if not isinstance(mandatory,(tuple,list)) or len(mandatory)>32:
        raise ValueError("Invalid mandatory channels")
    names=tuple(dict.fromkeys(requested))
    if any(k not in channels for k in names) or not set(mandatory)<=set(names):
        raise ValueError("Unknown channel")
    if any(k not in channels or type(v) is not bool for k,v in preferences.items()):
        raise ValueError("Invalid preferences")
    selected=tuple(k for k in names if k in mandatory or preferences.get(k,False))
    return DeliveryPlan(selected,tuple(k for k in names if k not in selected))

def deliver_preferred(channels,recipient,message,requested,preferences,*,mandatory=()):
    plan=plan_delivery(requested,preferences,channels,mandatory=mandatory)
    return plan,fanout(channels,recipient,message,selected=plan.selected)

def recipient_requests(requests,*,maximum=100):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=500:raise ValueError("Invalid recipient limit")
    rows=tuple(islice(requests,maximum+1))
    if len(rows)>maximum:raise ValueError("Too many recipients")
    result={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"recipient","requested","preferences"}:raise ValueError("Invalid request")
        recipient=row["recipient"]
        if not isinstance(recipient,str) or not 1<=len(recipient)<=512 or recipient in result or any(ord(c)<32 or ord(c)==127 for c in recipient):raise ValueError("Invalid recipient")
        result[recipient]=row
    return result

def recipient_delivery_plans(channels,requests,*,maximum=100,mandatory=()):
    return {key:plan_delivery(row["requested"],row["preferences"],channels,mandatory=mandatory) for key,row in recipient_requests(requests,maximum=maximum).items()}

def recipient_delivery_report(plans):
    from collections import Counter
    if not isinstance(plans,dict) or any(not isinstance(v,DeliveryPlan) for v in plans.values()):raise ValueError("Invalid plans")
    return {"recipients":len(plans),"selected":dict(Counter(c for p in plans.values() for c in p.selected)),"suppressed":dict(Counter(c for p in plans.values() for c in p.suppressed))}

def recipient_delivery_authorize(plans,actor,authorize):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,r,c) is not True for r,p in plans.items() for c in p.selected):raise PermissionError("Delivery denied")
    return plans

def recipient_delivery_budget(plans,maximum):
    if type(maximum) is not int or not 0<=maximum<=16000:raise ValueError("Invalid delivery budget")
    if sum(len(p.selected) for p in plans.values())>maximum:raise ValueError("Delivery budget exceeded")
    return plans

def recipient_delivery_execute(channels,requests,message_for,*,actor,authorize,maximum=100,max_deliveries=500):
    from .orm_tools import sync_call
    if not callable(message_for):raise TypeError("Expected message factory")
    plans=recipient_delivery_budget(recipient_delivery_plans(channels,requests,maximum=maximum),max_deliveries)
    recipient_delivery_authorize(plans,actor,authorize)
    messages={r:sync_call(message_for,r) for r,p in plans.items() if p.selected}
    return {r:fanout(channels,r,messages[r],selected=p.selected) for r,p in plans.items() if p.selected}

def recipient_delivery_preview(channels,requests,*,actor,authorize,maximum=100):
    plans=recipient_delivery_plans(channels,requests,maximum=maximum)
    return recipient_delivery_report(recipient_delivery_authorize(plans,actor,authorize))

def recipient_delivery_suppressed(plans):
    return tuple(r for r,p in plans.items() if not p.selected)

def recipient_delivery_changes(previous,current):
    if previous.keys()!=current.keys():raise ValueError("Recipient inventory changed")
    return {r:{"added":tuple(c for c in current[r].selected if c not in previous[r].selected),"removed":tuple(c for c in previous[r].selected if c not in current[r].selected)} for r in previous if previous[r]!=current[r]}

def recipient_preference_provider(channels,requested,preferences_for):
    from .orm_tools import sync_call
    if not callable(preferences_for):raise TypeError("Expected preferences callback")
    requested=tuple(requested)
    def provider(recipient):
        return plan_delivery(requested,sync_call(preferences_for,recipient),channels)
    return provider

def consent_plan_inventory(plans):
    if not isinstance(plans,dict) or len(plans)>500:raise ValueError('Invalid plans')
    for k,v in plans.items():
        if not isinstance(k,str) or not k or not isinstance(v,DeliveryPlan) or not isinstance(v.selected,tuple) or not isinstance(v.suppressed,tuple) or len(v.selected)+len(v.suppressed)>32 or any(not isinstance(c,str) or not c for c in v.selected+v.suppressed) or len(set(v.selected+v.suppressed))!=len(v.selected)+len(v.suppressed):raise ValueError('Invalid plan')
    return dict(plans)

def consent_plan_documents(plans):
    return {k:{'selected':v.selected,'suppressed':v.suppressed} for k,v in consent_plan_inventory(plans).items()}

def consent_plan_restore(documents):
    if not isinstance(documents,dict) or len(documents)>500 or any(not isinstance(v,dict) or set(v)!={'selected','suppressed'} or any(not isinstance(v[k],(list,tuple)) for k in v) for v in documents.values()):raise ValueError('Invalid documents')
    return consent_plan_inventory({k:DeliveryPlan(tuple(v['selected']),tuple(v['suppressed'])) for k,v in documents.items()})

def consent_plan_digest(plans):
    import hashlib,json
    return hashlib.sha256(json.dumps(consent_plan_documents(plans),sort_keys=True).encode()).hexdigest()

def consent_plan_verify(plans,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(consent_plan_digest(plans),digest):raise ValueError('Plan mismatch')
    return consent_plan_inventory(plans)

def consent_plan_recheck(plans,channels,preferences_for):
    from .orm_tools import sync_call
    if not callable(preferences_for):raise TypeError('Expected preferences')
    rows=consent_plan_inventory(plans);result={}
    for k,v in rows.items():
        current=plan_delivery(list(v.selected),sync_call(preferences_for,k),channels)
        result[k]=DeliveryPlan(current.selected,(*v.suppressed,*current.suppressed))
    return result

def consent_revocations(before,after):
    a,b=map(consent_plan_inventory,(before,after))
    if a.keys()!=b.keys() or any(not set(b[k].selected)<=set(v.selected) for k,v in a.items()):raise ValueError('Consent expanded')
    return {k:tuple(c for c in v.selected if c not in b[k].selected) for k,v in a.items()}

def consent_dispatch_rechecked(channels,plans,message_for,preferences_for,*,actor,authorize,max_deliveries=500):
    from .orm_tools import sync_call
    if not callable(message_for):raise TypeError('Expected message factory')
    current=consent_plan_recheck(plans,channels,preferences_for)
    recipient_delivery_authorize(recipient_delivery_budget(current,max_deliveries),actor,authorize)
    result={}
    for k,v in current.items():
        if v.selected:result[k]=fanout(channels,k,sync_call(message_for,k),selected=v.selected)
    return result

def consent_plan_require_unchanged(before,after):
    rows=consent_revocations(before,after)
    if any(rows.values()):raise PermissionError('Consent revoked')
    return consent_plan_inventory(after)

def consent_plan_report(before,after):
    revoked=consent_revocations(before,after)
    return {**recipient_delivery_report(after),'revoked':revoked,'revoked_count':sum(map(len,revoked.values()))}
