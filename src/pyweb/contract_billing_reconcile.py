def _amount(n):
    if type(n) is not int or not 0<=n<2**63:
        raise ValueError("Invalid amount")
    return n

def settlement_total(amounts):
    return _amount(sum(_amount(n) for n in amounts))

def settlement_difference(expected,actual):
    return _amount(actual)-_amount(expected)

def settlement_status(expected,actual):
    delta=settlement_difference(expected,actual)
    return "balanced" if delta==0 else "short" if delta<0 else "excess"

def fee_net(gross,fee):
    gross,fee=_amount(gross),_amount(fee)
    if fee>gross:
        raise ValueError("Fee exceeds gross")
    return gross-fee

def reconciliation_summary(expected,amounts):
    actual=settlement_total(amounts)
    return {"actual":actual,"difference":settlement_difference(expected,actual),"status":settlement_status(expected,actual)}
