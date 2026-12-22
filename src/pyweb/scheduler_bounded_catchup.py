"""Plan missed epoch slots without running tasks or claiming distributed leases."""
from dataclasses import dataclass
from .scheduler_deterministic_jitter import jittered_slot

@dataclass(frozen=True)
class CatchupPlan:
    slots: tuple
    skipped: int
    next_slot: int

def catchup_plan(name, *, last_slot, now, period, maximum=10, jitter=1, strategy="latest"):
    if not isinstance(name,str) or not name or len(name)>128:
        raise ValueError("Invalid task name")
    if any(type(x) is not int for x in (last_slot,now,period,maximum,jitter)) or not 0<=last_slot<=now<=2**63-1 or not 1<=period<=86400 or not 1<=maximum<=1000 or not 1<=jitter<=period:
        raise ValueError("Invalid slot policy")
    if strategy not in ("latest","oldest"):
        raise ValueError("Unknown catch-up strategy")
    count=(now-last_slot)//period
    if count and jittered_slot(name,last_slot+count*period,jitter)>now:
        count-=1
    take=min(count,maximum)
    offset=count-take if strategy=="latest" else 0
    slots=tuple(last_slot+i*period for i in range(offset+1,offset+take+1))
    return CatchupPlan(slots,count-take,last_slot+(count+1)*period)

def catchup_document(plan):
    if not isinstance(plan,CatchupPlan) or not isinstance(plan.slots,tuple) or len(plan.slots)>1000 or any(type(v) is not int or v<0 for v in plan.slots) or any(a>=b for a,b in zip(plan.slots,plan.slots[1:])) or type(plan.skipped) is not int or plan.skipped<0 or type(plan.next_slot) is not int or plan.next_slot<0 or plan.slots and plan.next_slot<=plan.slots[-1]:raise ValueError('Invalid plan')
    return {'slots':list(plan.slots),'skipped':plan.skipped,'next_slot':plan.next_slot}

def catchup_restore(document):
    if not isinstance(document,dict) or set(document)!={'slots','skipped','next_slot'} or not isinstance(document['slots'],(tuple,list)):raise ValueError('Invalid document')
    plan=CatchupPlan(tuple(document['slots']),document['skipped'],document['next_slot']);catchup_document(plan);return plan

def catchup_digest(plan):
    import hashlib,json
    return hashlib.sha256(json.dumps(catchup_document(plan),sort_keys=True).encode()).hexdigest()

def catchup_verify(plan,digest):
    import hmac
    if not isinstance(digest,str) or not hmac.compare_digest(catchup_digest(plan),digest):raise ValueError('Plan mismatch')
    return plan

def catchup_pending(plan,completed):
    catchup_document(plan)
    if not isinstance(completed,(tuple,list)) or len(completed)>1000 or tuple(completed)!=plan.slots[:len(completed)]:raise ValueError('Completed slots must form prefix')
    return plan.slots[len(completed):]

def catchup_checkpoint(plan,completed=()):
    catchup_pending(plan,completed)
    return {'digest':catchup_digest(plan),'completed':tuple(completed)}

def catchup_checkpoint_advance(plan,checkpoint,slot):
    if not isinstance(checkpoint,dict) or set(checkpoint)!={'digest','completed'}:raise ValueError('Invalid checkpoint')
    catchup_verify(plan,checkpoint['digest']);pending=catchup_pending(plan,checkpoint['completed'])
    if not pending or pending[0]!=slot:raise ValueError('Unexpected slot')
    return catchup_checkpoint(plan,(*checkpoint['completed'],slot))

def catchup_checkpoint_report(plan,checkpoint):
    catchup_verify(plan,checkpoint['digest']);pending=catchup_pending(plan,checkpoint['completed'])
    return {'completed':len(checkpoint['completed']),'pending':len(pending),'skipped':plan.skipped,'next_pending':pending[0] if pending else None}

def catchup_execute(plan,checkpoint,handler,save):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(save):raise TypeError('Expected callbacks')
    catchup_verify(plan,checkpoint['digest'])
    for slot in catchup_pending(plan,checkpoint['completed']):
        sync_call(handler,slot);checkpoint=catchup_checkpoint_advance(plan,checkpoint,slot);sync_call(save,checkpoint)
    return checkpoint

def catchup_require_no_skips(plan):
    catchup_document(plan)
    if plan.skipped:raise RuntimeError('Catch-up slots omitted')
    return plan
