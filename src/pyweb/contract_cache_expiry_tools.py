def _seconds(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid seconds")
    return value

def expires_at(now,ttl):
    return _seconds(_seconds(now)+_seconds(ttl))

def remaining_ttl(now,expiry):
    return max(0,_seconds(expiry)-_seconds(now))

def is_expired(now,expiry):
    return _seconds(now)>=_seconds(expiry)

def capped_expiry(now,ttl,maximum):
    return expires_at(now,min(_seconds(ttl),_seconds(maximum)))

def refresh_due(now,expiry,threshold):
    return remaining_ttl(now,expiry)<=_seconds(threshold)
