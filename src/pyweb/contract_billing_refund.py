def _validate(captured,refunded):
    if any(type(v) is not int or not 0<=v<2**63 for v in (captured,refunded)) or refunded>captured:
        raise ValueError("Invalid refund balance")

def refundable_balance(captured,refunded):
    _validate(captured,refunded)
    return captured-refunded

def can_refund(captured,refunded,amount):
    if type(amount) is not int or amount<=0:
        raise ValueError("Invalid amount")
    return amount<=refundable_balance(captured,refunded)

def refund_total(captured,refunded,amount):
    if not can_refund(captured,refunded,amount):
        raise ValueError("Insufficient refundable balance")
    return refunded+amount

def refund_status(captured,refunded):
    _validate(captured,refunded)
    return "none" if refunded==0 else "full" if refunded==captured else "partial"

def refund_fraction(captured,refunded):
    _validate(captured,refunded)
    return refunded/captured if captured else 0.0
