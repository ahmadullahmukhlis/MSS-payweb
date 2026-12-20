def _integer(value):
    if type(value) is not int:
        raise ValueError("Expected integer minor units")
    return value

def net_amount(gross, discount):
    gross,discount=map(_integer,(gross,discount))
    if not 0<=discount<=gross:
        raise ValueError("Invalid discount")
    return gross-discount

def outstanding_amount(total, paid):
    total,paid=map(_integer,(total,paid))
    if min(total,paid)<0:
        raise ValueError("Invalid balance")
    return max(0,total-paid)

def overpayment(total,paid):
    total,paid=map(_integer,(total,paid))
    if min(total,paid)<0:
        raise ValueError("Invalid balance")
    return max(0,paid-total)

def signed_adjustment(total,adjustment):
    return _integer(total)+_integer(adjustment)

def tax_inclusive_total(net,tax):
    net,tax=map(_integer,(net,tax))
    if min(net,tax)<0:
        raise ValueError("Invalid tax")
    return net+tax
