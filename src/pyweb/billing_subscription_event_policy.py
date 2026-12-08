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
