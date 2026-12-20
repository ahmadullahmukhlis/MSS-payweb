def effective_priority(priority, waited_seconds, *, interval=60, ceiling=100):
    """Increase priority by one per full waiting interval, up to a ceiling."""
    if any(type(v) is not int for v in (priority,waited_seconds,interval,ceiling)):
        raise ValueError("Expected integer policy")
    if not 0<=priority<=ceiling<=1000000 or not 0<=waited_seconds<2**63 or interval<=0:
        raise ValueError("Invalid aging policy")
    return min(ceiling,priority+waited_seconds//interval)
