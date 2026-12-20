def pivot_difference(current,requested):
    current=set(current)
    requested=set(requested)
    if None in current or None in requested: raise ValueError("Null identity")
    return {"attach":frozenset(requested-current),"detach":frozenset(current-requested),"keep":frozenset(current&requested)}
