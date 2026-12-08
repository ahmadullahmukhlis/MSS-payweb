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
