def error_budget(requests, failures, *, target_ppm=999000):
    """Report allowed failures and remaining budget using integer arithmetic."""
    if any(type(v) is not int for v in (requests,failures,target_ppm)) or not 0<=failures<=requests<2**63 or not 0<=target_ppm<=1000000:
        raise ValueError("Invalid service counters")
    allowed=requests*(1000000-target_ppm)//1000000
    return {"allowed":allowed,"remaining":allowed-failures,"breached":failures>allowed}
