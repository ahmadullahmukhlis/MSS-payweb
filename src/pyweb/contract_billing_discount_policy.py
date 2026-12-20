def _check(n):
    if type(n) is not int or not 0<=n<2**63:
        raise ValueError("Invalid amount")
    return n
def fixed_discount(total,discount):
    return min(_check(total),_check(discount))
def percentage_discount(total,bps):
    if type(bps) is not int or not 0<=bps<=10000:
        raise ValueError("Invalid rate")
    return (_check(total)*bps+5000)//10000
def discounted_total(total,discount):
    return total-fixed_discount(total,discount)
def capped_discount(total,bps,cap):
    return min(percentage_discount(total,bps),_check(cap))
def discount_summary(total,discount):
    actual=fixed_discount(total,discount)
    return {"discount":actual,"net":total-actual}
