def _check(total,credited):
    if any(type(x) is not int or not 0<=x<2**63 for x in (total,credited)) or credited>total:
        raise ValueError("Invalid credit balance")
def credit_remaining(total,credited):
    _check(total,credited)
    return total-credited
def credit_allowed(total,credited,amount):
    if type(amount) is not int or amount<=0:
        raise ValueError("Invalid amount")
    return amount<=credit_remaining(total,credited)
def apply_credit(total,credited,amount):
    if not credit_allowed(total,credited,amount):
        raise ValueError("Credit exceeds balance")
    return credited+amount
def credit_status(total,credited):
    _check(total,credited)
    return "none" if not credited else "full" if total==credited else "partial"
def credit_summary(total,credited):
    return {"remaining":credit_remaining(total,credited),"status":credit_status(total,credited)}
