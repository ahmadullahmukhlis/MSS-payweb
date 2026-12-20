def _validate(authorized,captured):
    if any(type(x) is not int or not 0<=x<2**63 for x in (authorized,captured)) or captured>authorized:
        raise ValueError("Invalid authorization balance")

def capturable(authorized,captured):
    _validate(authorized,captured)
    return authorized-captured

def capture_allowed(authorized,captured,amount):
    if type(amount) is not int or amount<=0:
        raise ValueError("Invalid capture amount")
    return amount<=capturable(authorized,captured)

def capture_balance(authorized,captured,amount):
    if not capture_allowed(authorized,captured,amount):
        raise ValueError("Capture exceeds authorization")
    return captured+amount

def capture_status(authorized,captured):
    _validate(authorized,captured)
    return "uncaptured" if captured==0 else "full" if captured==authorized else "partial"

def capture_fraction(authorized,captured):
    _validate(authorized,captured)
    return captured/authorized if authorized else 0.0
