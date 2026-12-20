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
