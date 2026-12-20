def pivot_difference(current,requested):
    from itertools import islice
    def identities(values):
        if isinstance(values,(str,bytes)):raise ValueError("Expected identity inventory")
        rows=tuple(islice(values,10001))
        if len(rows)>10000:raise ValueError("Too many identities")
        return set(rows)
    current=identities(current)
    requested=identities(requested)
    if None in current or None in requested: raise ValueError("Null identity")
    return {"attach":frozenset(requested-current),"detach":frozenset(current-requested),"keep":frozenset(current&requested)}
