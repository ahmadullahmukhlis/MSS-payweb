def retry_delay(attempt, *, base=1, cap=300, multiplier=2):
    """Calculate a saturating integer delay for a one-based attempt."""
    if any(type(v) is not int for v in (attempt,base,cap,multiplier)):
        raise ValueError("Expected integers")
    if not 1<=attempt<=10000 or not 1<=base<=cap<=86400 or not 1<=multiplier<=100:
        raise ValueError("Invalid retry policy")
    delay=base
    for _ in range(attempt-1):
        if delay>=cap or multiplier==1:
            break
        delay=min(cap,delay*multiplier)
    return delay
