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

def validate_refunds(refunds,*,limit=1000):
    from itertools import islice
    if type(limit) is not int or not 1<=limit<=10000:
        raise ValueError("Invalid refund limit")
    rows=tuple(islice(refunds,limit+1))
    if len(rows)>limit:
        raise ValueError("Refund limit exceeded")
    refund_balance(0,rows)
    return tuple(dict(row) for row in rows)

def refund_state_totals(refunds):
    totals={state:0 for state in ("succeeded","pending","failed","cancelled")}
    for row in validate_refunds(refunds):
        totals[row["state"]]+=row["amount_minor"]
    return totals

def refund_state_counts(refunds):
    from collections import Counter
    return dict(Counter(row["state"] for row in validate_refunds(refunds)))

def refund_state_report(captured_minor,refunds):
    rows=validate_refunds(refunds)
    return {**refund_balance(captured_minor,rows),"states":refund_state_counts(rows),"count":len(rows)}

def require_balanced_refund_report(captured_minor,refunds):
    report=refund_state_report(captured_minor,refunds)
    if report["overallocated"]:
        raise ValueError("Refunds exceed captured amount")
    return report

def refund_capacity(captured_minor,refunds,amount_minor):
    if type(amount_minor) is not int or amount_minor<1:
        raise ValueError("Invalid refund amount")
    report=require_balanced_refund_report(captured_minor,refunds)
    return {"requested":amount_minor,"available":report["available_minor"],"allowed":amount_minor<=report["available_minor"]}

def require_refund_capacity(captured_minor,refunds,amount_minor):
    report=refund_capacity(captured_minor,refunds,amount_minor)
    if not report["allowed"]:
        raise ValueError("Refund capacity exceeded")
    return report

def refund_changes(previous,current):
    a={r["id"]:r for r in validate_refunds(previous)}
    b={r["id"]:r for r in validate_refunds(current)}
    return {"added":tuple(sorted(b.keys()-a.keys())),"removed":tuple(sorted(a.keys()-b.keys())),"changed":tuple(sorted(k for k in a.keys()&b.keys() if (a[k]["state"],a[k]["amount_minor"])!=(b[k]["state"],b[k]["amount_minor"])))}

def pending_refunds(refunds):
    return tuple(r["id"] for r in validate_refunds(refunds) if r["state"]=="pending")

def reconcile_settled_total(captured_minor,refunds,expected_minor):
    if type(expected_minor) is not int or expected_minor<0:
        raise ValueError("Invalid expected amount")
    actual=require_balanced_refund_report(captured_minor,refunds)["refunded_minor"]
    return {"actual":actual,"expected":expected_minor,"difference":actual-expected_minor,"matched":actual==expected_minor}

def refund_index(refunds,*,limit=1000):
    return {row["id"]:row for row in validate_refunds(refunds,limit=limit)}

def refund_transition(previous,current):
    a,b=refund_index([previous]),refund_index([current])
    if a.keys()!=b.keys():raise ValueError("Refund identity changed")
    old,new=next(iter(a.values())),next(iter(b.values()))
    if old["amount_minor"]!=new["amount_minor"]:raise ValueError("Refund amount changed")
    if old["state"]!=new["state"] and old["state"]!="pending":raise ValueError("Terminal refund changed")
    return new

def reconcile_refund_snapshot(previous,current,*,limit=1000):
    a,b=refund_index(previous,limit=limit),refund_index(current,limit=limit)
    if not a.keys()<=b.keys():raise ValueError("Refund disappeared")
    for key in a:refund_transition(a[key],b[key])
    return tuple(b.values())

def refund_snapshot_gate(captured_minor,previous,current,*,limit=1000):
    rows=reconcile_refund_snapshot(previous,current,limit=limit)
    return require_balanced_refund_report(captured_minor,rows)

def refund_terminal_inventory(refunds,*,limit=1000):
    return tuple(row["id"] for row in refund_index(refunds,limit=limit).values() if row["state"]!="pending")

def refund_settlement_movements(previous,current,*,limit=1000):
    a=refund_index(previous,limit=limit)
    b=refund_index(reconcile_refund_snapshot(a.values(),current,limit=limit),limit=limit)
    return tuple({"id":key,"amount_minor":row["amount_minor"]} for key,row in b.items() if row["state"]=="succeeded" and (key not in a or a[key]["state"]!="succeeded"))

def refund_reservation_plan(captured_minor,refunds,requests,*,limit=1000):
    rows=refund_index(refunds,limit=limit)
    proposed=refund_index(requests,limit=limit)
    if rows.keys()&proposed.keys() or any(row["state"]!="pending" for row in proposed.values()):raise ValueError("Invalid reservations")
    if len(rows)+len(proposed)>limit:raise ValueError("Inventory exceeds budget")
    balance=require_balanced_refund_report(captured_minor,tuple(rows.values())+tuple(proposed.values()))
    return {"reservations":tuple(proposed.values()),"balance":balance}

def refund_snapshot_digest(refunds,*,limit=1000):
    import hashlib,json
    rows=refund_index(refunds,limit=limit)
    raw=json.dumps([(key,rows[key]["amount_minor"],rows[key]["state"]) for key in sorted(rows)],separators=(",",":"))
    return hashlib.sha256(raw.encode()).hexdigest()

def refund_require_snapshot(refunds,expected,*,limit=1000):
    import hmac
    if not isinstance(expected,str) or len(expected)!=64 or not hmac.compare_digest(refund_snapshot_digest(refunds,limit=limit),expected):
        raise ValueError("Refund snapshot changed")
    return True

def refund_reconciliation_report(captured_minor,previous,current,*,limit=1000):
    previous=validate_refunds(previous,limit=limit)
    rows=reconcile_refund_snapshot(previous,current,limit=limit)
    return {"balance":require_balanced_refund_report(captured_minor,rows),"movements":refund_settlement_movements(previous,rows,limit=limit),"digest":refund_snapshot_digest(rows,limit=limit)}
