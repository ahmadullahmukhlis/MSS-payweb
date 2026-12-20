def _tiers(amount,tiers):
    if type(amount) is not int or not 0<=amount<2**63 or not isinstance(tiers,(list,tuple)) or not 1<=len(tiers)<=1000:
        raise ValueError("Invalid fee schedule")
    previous=0
    for limit,rate in tiers:
        if type(limit) is not int or limit<=previous or type(rate) is not int or not 0<=rate<=10000:
            raise ValueError("Invalid tier")
        previous=limit
    if amount>previous:
        raise ValueError("Amount exceeds schedule")
    return tiers
def tier_breakdown(amount,tiers):
    tiers=_tiers(amount,tiers)
    previous=0
    rows=[]
    for limit,rate in tiers:
        taxable=max(0,min(amount,limit)-previous)
        rows.append((taxable,rate,(taxable*rate+5000)//10000))
        previous=limit
    return tuple(rows)
def tier_fee(amount,tiers):
    return sum(row[2] for row in tier_breakdown(amount,tiers))
def tier_net(amount,tiers):
    return amount-tier_fee(amount,tiers)
def tier_gross(amount,tiers):
    return amount+tier_fee(amount,tiers)
def active_tiers(amount,tiers):
    return sum(row[0]>0 for row in tier_breakdown(amount,tiers))
