from itertools import islice

def refund_balance(captured_minor,refunds,*,maximum=10000):
    if type(captured_minor) is not int or not 0<=captured_minor<=10**15 or type(maximum) is not int or not 1<=maximum<=100000: raise ValueError("Invalid refund policy")
    rows=list(islice(refunds,maximum+1))
    if len(rows)>maximum: raise ValueError("Refund inventory exceeded")
    seen=set()
    settled=pending=0
    for row in rows:
        if not isinstance(row,dict): raise ValueError("Invalid refund record")
        key,amount,state=(row.get(k) for k in ("id","amount_minor","state"))
        if not isinstance(key,str) or not 1<=len(key)<=160 or key in seen or type(amount) is not int or not 1<=amount<=10**15 or not isinstance(state,str) or state not in {"succeeded","pending","failed","cancelled"}: raise ValueError("Invalid refund record")
        seen.add(key)
        if state=="succeeded": settled+=amount
        elif state=="pending": pending+=amount
    available=captured_minor-settled-pending
    return {"captured_minor":captured_minor,"refunded_minor":settled,"pending_minor":pending,"available_minor":max(0,available),"overallocated":available<0}

def bounded_refund_balance(captured_minor,refunds,*,limit=1000):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=10000:raise ValueError("Invalid refund limit")
    rows=list(islice(refunds,limit+1))
    if len(rows)>limit:raise ValueError("Refund budget exceeded")
    return refund_balance(captured_minor,rows)

def validate_balance(balance):
    keys=("captured_minor","refunded_minor","pending_minor","available_minor")
    if not isinstance(balance,dict) or any(type(balance.get(k)) is not int or balance[k]<0 for k in keys) or type(balance.get("overallocated")) is not bool:raise ValueError("Invalid refund balance")
    remaining=balance["captured_minor"]-balance["refunded_minor"]-balance["pending_minor"]
    if balance["available_minor"]!=max(0,remaining) or balance["overallocated"]!=(remaining<0):raise ValueError("Inconsistent refund balance")
    return balance

def reserved_minor(balance):
    b=validate_balance(balance)
    return b["refunded_minor"]+b["pending_minor"]

def overallocated_minor(balance):
    return max(0,reserved_minor(balance)-balance["captured_minor"])

def can_refund(balance,amount):
    if type(amount) is not int or amount<=0:raise ValueError("Invalid refund amount")
    b=validate_balance(balance)
    return not b["overallocated"] and amount<=b["available_minor"]

def require_refundable(balance,amount):
    if not can_refund(balance,amount):raise ValueError("Refund exceeds available amount")
    return amount

def settlement_ratio(balance):
    from fractions import Fraction
    b=validate_balance(balance)
    return Fraction(b["refunded_minor"],b["captured_minor"]) if b["captured_minor"] else None

def balance_changes(previous,current):
    a=validate_balance(previous);b=validate_balance(current)
    if a["captured_minor"]!=b["captured_minor"]:raise ValueError("Captured amount changed")
    return {k:b[k]-a[k] for k in ("refunded_minor","pending_minor","available_minor")}

def refund_report(captured_minor,refunds,*,limit=1000):
    balance=bounded_refund_balance(captured_minor,refunds,limit=limit)
    return {"balance":balance,"reserved_minor":reserved_minor(balance),"excess_minor":overallocated_minor(balance)}

def require_balanced_refunds(balance):
    if validate_balance(balance)["overallocated"]:raise ValueError("Refunds exceed captured amount")
    return balance

