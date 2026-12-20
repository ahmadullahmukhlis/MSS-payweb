def aligned_slot(timestamp, interval, *, origin=0, next_slot=False):
    """Align an integer timestamp to a recurring slot relative to an origin."""
    if any(type(v) is not int for v in (timestamp,interval,origin)) or interval<=0 or type(next_slot) is not bool:
        raise ValueError("Invalid slot policy")
    slot=origin+((timestamp-origin)//interval)*interval
    return slot+interval if next_slot else slot
