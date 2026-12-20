from datetime import date, datetime
def parse_date(value):
    if isinstance(value,date) and not isinstance(value,datetime): return value
    if not isinstance(value,str) or len(value)!=10: raise ValueError("Expected ISO date")
    result=date.fromisoformat(value)
    if result.isoformat()!=value: raise ValueError("Expected ISO date")
    return result

def date_in_interval(value, start=None, end=None, *, inclusive=True):
    current=parse_date(value)
    first=parse_date(start) if start is not None else None
    last=parse_date(end) if end is not None else None
    if first is not None and last is not None and first>last: raise ValueError("Reversed interval")
    return (first is None or current>first or inclusive and current==first) and (last is None or current<last or inclusive and current==last)
