from datetime import datetime, timezone

def windows_overlap(start, end, other_start, other_end):
    """Compare aware half-open intervals in UTC, including DST transitions."""
    values=(start,end,other_start,other_end)
    if any(not isinstance(v,datetime) or v.utcoffset() is None for v in values):
        raise ValueError("Expected aware datetimes")
    a,b,c,d=(v.astimezone(timezone.utc) for v in values)
    if a>=b or c>=d:
        raise ValueError("Invalid window")
    return max(a,c)<min(b,d)
