from dataclasses import dataclass
from .orm_tools import sync_call

class ConfirmedNotDelivered(Exception):
    """Transport must raise only when no message recipient could have accepted delivery."""

@dataclass(frozen=True)
class MailAttempt:
    transport:str
    status:str

def transport_registry(transports):
    if not isinstance(transports,dict) or not 1<=len(transports)<=16 or any(not isinstance(k,str) or not k or not callable(v) for k,v in transports.items()):raise ValueError("Invalid transports")
    return dict(transports)

def transport_order(transports,order=None):
    names=tuple(transports) if order is None else tuple(order)
    if not names or len(names)>16 or len(set(names))!=len(names) or any(n not in transports for n in names):raise ValueError("Invalid transport order")
    return names

def failover_plan(transports,order=None):
    registry=transport_registry(transports)
    return tuple((n,registry[n]) for n in transport_order(registry,order))

def attempt_transport(name,transport,message):
    try:value=sync_call(transport,message)
    except ConfirmedNotDelivered:return MailAttempt(name,"not_delivered"),None
    return MailAttempt(name,"submitted"),value

def send_failover(transports,message,*,order=None):
    attempts=[]
    for name,transport in failover_plan(transports,order):
        attempt,result=attempt_transport(name,transport,message)
        attempts.append(attempt)
        if attempt.status=="submitted":return {"result":result,"attempts":tuple(attempts),"transport":name}
    return {"result":None,"attempts":tuple(attempts),"transport":None}

def require_submission(report):
    if report["transport"] is None:raise ConfirmedNotDelivered("All transports rejected delivery before submission")
    return report["result"]

def public_report(report):
    return {"submitted":report["transport"] is not None,"transport":report["transport"],"attempts":[{"transport":r.transport,"status":r.status} for r in report["attempts"]]}

def attempted_transports(report):
    return tuple(r.transport for r in report["attempts"])

def rejected_transports(report):
    return tuple(r.transport for r in report["attempts"] if r.status=="not_delivered")

def failover_sender(transports,*,order=None):
    registry=transport_registry(transports)
    names=transport_order(registry,order)
    return lambda message:require_submission(send_failover(registry,message,order=names))
