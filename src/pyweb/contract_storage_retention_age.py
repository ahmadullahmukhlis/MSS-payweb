def _seconds(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid time")
    return value

def object_age(created,now):
    created,now=_seconds(created),_seconds(now)
    if created>now:
        raise ValueError("Future creation time")
    return now-created

def retention_expiry(created,retention):
    return _seconds(_seconds(created)+_seconds(retention))

def retention_elapsed(created,now,retention):
    return object_age(created,now)>=_seconds(retention)

def retention_remaining(created,now,retention):
    return max(0,_seconds(retention)-object_age(created,now))

def expired_objects(objects,now,retention):
    if not isinstance(objects,dict) or len(objects)>10000:
        raise ValueError("Invalid inventory")
    return tuple(k for k,v in objects.items() if retention_elapsed(v,now,retention))
