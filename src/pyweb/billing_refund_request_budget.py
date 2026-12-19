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
