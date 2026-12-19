def refund_balance(captured_minor,refunds):
    if type(captured_minor) is not int or captured_minor<0: raise ValueError("Invalid captured amount")
    seen=set()
    settled=pending=0
    for row in refunds:
        key,amount,state=row["id"],row["amount_minor"],row["state"]
        if not isinstance(key,str) or not key or key in seen or type(amount) is not int or amount<=0 or state not in {"succeeded","pending","failed","cancelled"}:
            raise ValueError("Invalid refund record")
        seen.add(key)
        if state=="succeeded":settled+=amount
        elif state=="pending":pending+=amount
    available=captured_minor-settled-pending
    return {"captured_minor":captured_minor,"refunded_minor":settled,"pending_minor":pending,"available_minor":max(0,available),"overallocated":available<0}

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

def refund_report(captured_minor,refunds):
    rows=validate_refunds(refunds)
    return {**refund_balance(captured_minor,rows),"states":refund_state_counts(rows),"count":len(rows)}

def require_balanced_refunds(captured_minor,refunds):
    report=refund_report(captured_minor,refunds)
    if report["overallocated"]:
        raise ValueError("Refunds exceed captured amount")
    return report

def refund_capacity(captured_minor,refunds,amount_minor):
    if type(amount_minor) is not int or amount_minor<1:
        raise ValueError("Invalid refund amount")
    report=require_balanced_refunds(captured_minor,refunds)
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
    actual=require_balanced_refunds(captured_minor,refunds)["refunded_minor"]
    return {"actual":actual,"expected":expected_minor,"difference":actual-expected_minor,"matched":actual==expected_minor}
