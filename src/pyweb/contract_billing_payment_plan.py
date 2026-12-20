def _plan(due,paid):
    if not isinstance(due,(list,tuple)) or not isinstance(paid,(list,tuple)) or len(due)!=len(paid) or len(due)>10000 or any(type(n) is not int or n<0 for n in (*due,*paid)) or any(p>d for d,p in zip(due,paid)):
        raise ValueError("Invalid payment plan")
    return tuple(d-p for d,p in zip(due,paid))
def remaining_installments(due,paid):
    return _plan(due,paid)
def plan_balance(due,paid):
    return sum(_plan(due,paid))
def completed_installments(due,paid):
    return sum(n==0 for n in _plan(due,paid))
def next_unpaid_installment(due,paid):
    return next((i for i,n in enumerate(_plan(due,paid)) if n),None)
def plan_complete(due,paid):
    return not any(_plan(due,paid))
