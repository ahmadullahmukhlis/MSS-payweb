def deduplication_slot(timestamp, window, *, origin=0):
    """Return a stable integer window identity for a notification event."""
    if any(type(v) is not int for v in (timestamp,window,origin)) or not 1<=window<=86400:
        raise ValueError("Invalid window")
    return (timestamp-origin)//window
