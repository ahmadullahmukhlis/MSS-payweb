"""Assess refund proposals without reserving money or issuing provider requests."""
from itertools import islice
from .billing_refund_reconciliation import refund_balance

def refund_plan(captured,refunds,requested,*,minimum=1,maximum=10**15,limit=1000):
    if any(type(v) is not int for v in (captured,requested,minimum,maximum,limit)) or not 0<=captured<=10**15 or not 1<=minimum<=maximum<=10**15 or not 1<=limit<=10000:
        raise ValueError("Invalid refund policy")
    if not minimum<=requested<=maximum:
        raise ValueError("Refund outside policy")
    rows=list(islice(refunds,limit+1))
    if len(rows)>limit: raise ValueError("Refund history exceeds limit")
    balance=refund_balance(captured,rows)
    if balance["overallocated"] or requested>balance["available_minor"]:
        raise ValueError("Insufficient refundable balance")
    return {**balance,"requested_minor":requested,"remaining_minor":balance["available_minor"]-requested}


def refund_batch_plan(captured,refunds,requests,*,minimum=1,maximum=10**15,limit=1000,max_requests=100):
    """Preview an ordered batch without issuing refunds or reserving money."""
    if type(max_requests) is not int or not 1<=max_requests<=1000:
        raise ValueError("Invalid refund batch limit")
    rows=list(islice(requests,max_requests+1))
    if not 1<=len(rows)<=max_requests or any(type(v) is not int for v in rows):
        raise ValueError("Invalid refund requests")
    # Validate individual bounds and existing ledger using the same single-refund policy.
    if type(minimum) is not int or type(maximum) is not int or not 1<=minimum<=maximum<=10**15 or any(not minimum<=v<=maximum for v in rows):
        raise ValueError("Refund outside policy")
    first=refund_plan(captured,refunds,rows[0],minimum=minimum,maximum=maximum,limit=limit)
    remaining=first["available_minor"]
    steps=[]
    for amount in rows:
        if amount>remaining: raise ValueError("Insufficient refundable balance")
        remaining-=amount
        steps.append({"requested_minor":amount,"remaining_minor":remaining})
    return {"available_minor":first["available_minor"],"requested_minor":sum(rows),
            "remaining_minor":remaining,"requests":steps}

def refund_available(captured,refunds,*,limit=1000):
    from .billing_refund_reconciliation import bounded_refund_balance,require_balanced_refunds
    return require_balanced_refunds(bounded_refund_balance(captured,refunds,limit=limit))['available_minor']

def refund_request_bounds(captured,refunds,*,minimum=1,maximum=10**15,limit=1000):
    if type(minimum) is not int or type(maximum) is not int or not 1<=minimum<=maximum<=10**15: raise ValueError('Invalid policy')
    upper=min(maximum,refund_available(captured,refunds,limit=limit))
    return (minimum,upper) if upper>=minimum else None

def refund_can_request(captured,refunds,requested,**options):
    if type(requested) is not int: raise ValueError('Invalid request')
    bounds=refund_request_bounds(captured,refunds,**options)
    return bounds is not None and bounds[0]<=requested<=bounds[1]

def refund_full_plan(captured,refunds,*,limit=1000):
    from .billing_refund_reconciliation import validate_refunds
    rows=validate_refunds(refunds,limit=limit);available=refund_available(captured,rows,limit=limit)
    return refund_plan(captured,rows,available,limit=limit) if available else None

def refund_plan_total(plan):
    if not isinstance(plan,dict) or any(type(plan.get(k)) is not int or plan[k]<0 for k in ('available_minor','requested_minor','remaining_minor')) or plan['requested_minor']+plan['remaining_minor']!=plan['available_minor']: raise ValueError('Invalid refund plan')
    return plan['requested_minor']

def refund_plan_fraction(plan):
    from fractions import Fraction
    requested=refund_plan_total(plan)
    return Fraction(requested,plan['available_minor']) if plan['available_minor'] else None

def refund_plan_exhausted(plan):
    refund_plan_total(plan)
    return plan['remaining_minor']==0

def refund_batch_count(plan):
    refund_plan_total(plan)
    steps=plan.get('requests')
    if not isinstance(steps,list) or not 1<=len(steps)<=1000: raise ValueError('Invalid steps')
    remaining=plan['available_minor']
    for step in steps:
        amount=step.get('requested_minor') if isinstance(step,dict) else None
        if type(amount) is not int or not 1<=amount<=remaining: raise ValueError('Invalid step')
        remaining-=amount
        if step.get('remaining_minor')!=remaining: raise ValueError('Invalid step balance')
    if remaining!=plan['remaining_minor']: raise ValueError('Inconsistent batch')
    return len(steps)

def refund_batch_summary(plan):
    return {'count':refund_batch_count(plan),'requested_minor':refund_plan_total(plan),'remaining_minor':plan['remaining_minor'],'exhausted':refund_plan_exhausted(plan)}

def refund_require_reserve(plan,minimum_remaining):
    if type(minimum_remaining) is not int or minimum_remaining<0: raise ValueError('Invalid reserve')
    refund_plan_total(plan)
    if plan['remaining_minor']<minimum_remaining: raise ValueError('Reserve would be breached')
    return plan

def refund_proposal_policy(*,minimum=1,maximum=10**15,minimum_remaining=0,max_requests=100):
    if any(type(v) is not int for v in (minimum,maximum,minimum_remaining,max_requests)) or not 1<=minimum<=maximum<=10**15 or not 0<=minimum_remaining<=10**15 or not 1<=max_requests<=1000:raise ValueError("Invalid refund policy")
    return {"minimum":minimum,"maximum":maximum,"minimum_remaining":minimum_remaining,"max_requests":max_requests}

def refund_proposal_entries(entries,*,maximum=100):
    import re
    if type(maximum) is not int or not 1<=maximum<=1000:raise ValueError("Invalid request budget")
    rows=tuple(islice(entries,maximum+1))
    if not 1<=len(rows)<=maximum:raise ValueError("Invalid proposal size")
    result={}
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"id","amount_minor"} or not isinstance(row["id"],str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",row["id"]) or row["id"] in result or type(row["amount_minor"]) is not int or row["amount_minor"]<1:raise ValueError("Invalid proposal")
        result[row["id"]]=row["amount_minor"]
    return result

def refund_proposal_plan(captured,refunds,entries,policy):
    policy=refund_proposal_policy(**policy)
    rows=refund_proposal_entries(entries,maximum=policy["max_requests"])
    plan=refund_batch_plan(captured,refunds,rows.values(),minimum=policy["minimum"],maximum=policy["maximum"],max_requests=policy["max_requests"])
    refund_require_reserve(plan,policy["minimum_remaining"])
    return {"entries":rows,"plan":plan}

def refund_proposal_authorize(proposal,*,actor,authorize,payment):
    from .orm_tools import sync_call
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,payment,key,amount) is not True for key,amount in proposal["entries"].items()):raise PermissionError("Refund denied")
    return proposal

def refund_proposal_digest(proposal,payment):
    import json,hashlib
    if not isinstance(payment,str) or not payment or len(payment)>256:raise ValueError("Invalid payment identity")
    return hashlib.sha256(json.dumps([payment,proposal],sort_keys=True,separators=(",",":")).encode()).hexdigest()

def refund_proposal_preview(captured,refunds,entries,policy,*,actor,authorize,payment):
    proposal=refund_proposal_authorize(refund_proposal_plan(captured,refunds,entries,policy),actor=actor,authorize=authorize,payment=payment)
    return {"proposal":proposal,"digest":refund_proposal_digest(proposal,payment)}

def refund_proposal_confirm(captured,refunds,entries,policy,*,actor,authorize,payment,expected):
    import hmac,re
    result=refund_proposal_preview(captured,refunds,entries,policy,actor=actor,authorize=authorize,payment=payment)
    if not isinstance(expected,str) or not re.fullmatch(r"[a-f0-9]{64}",expected) or not hmac.compare_digest(expected,result["digest"]):raise ValueError("Refund plan changed")
    return result["proposal"]

def refund_proposal_report(proposal):
    return {**refund_batch_summary(proposal["plan"]),"identifiers":tuple(proposal["entries"])}

def refund_proposal_select(entries,identifiers):
    rows=refund_proposal_entries(entries)
    if not isinstance(identifiers,(list,tuple)) or not identifiers or len(set(identifiers))!=len(identifiers) or not set(identifiers)<=rows.keys():raise ValueError("Invalid selection")
    return tuple({"id":key,"amount_minor":rows[key]} for key in identifiers)

def refund_proposal_service(policy,authorize):
    policy=refund_proposal_policy(**policy)
    if not callable(authorize):raise TypeError("Expected policy")
    return lambda captured,refunds,entries,actor,payment:refund_proposal_preview(captured,refunds,entries,policy,actor=actor,authorize=authorize,payment=payment)
