def remaining_freshness(max_age, age, resident_seconds):
    """Compute remaining cache freshness from nonnegative integer seconds."""
    if any(type(v) is not int or not 0<=v<2**63 for v in (max_age,age,resident_seconds)):
        raise ValueError("Invalid cache age")
    return max(0,max_age-age-resident_seconds)
