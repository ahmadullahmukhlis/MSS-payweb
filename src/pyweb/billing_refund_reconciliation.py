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
