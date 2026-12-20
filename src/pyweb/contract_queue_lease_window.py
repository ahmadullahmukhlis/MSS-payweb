def _time(n):
    if type(n) is not int or not 0<=n<2**63:
        raise ValueError("Invalid timestamp")
    return n

def lease_expiry(now,duration):
    if _time(duration)==0:
        raise ValueError("Empty lease")
    return _time(_time(now)+duration)

def lease_active(now,expiry):
    return _time(now)<_time(expiry)

def lease_remaining(now,expiry):
    return max(0,_time(expiry)-_time(now))

def lease_renewal(now,expiry,duration):
    if not lease_active(now,expiry):
        raise ValueError("Lease expired")
    return max(expiry,lease_expiry(now,duration))

def lease_renewal_due(now,expiry,threshold):
    return lease_active(now,expiry) and lease_remaining(now,expiry)<=_time(threshold)
