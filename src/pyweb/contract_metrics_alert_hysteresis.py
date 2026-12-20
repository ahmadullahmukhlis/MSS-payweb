import math
def _validate(value,low,high):
    if any(type(v) not in (int,float) or not -1e100<=v<=1e100 for v in (value,low,high)) or low>=high:
        raise ValueError("Invalid thresholds")
def alert_active(value,low,high,previous=False):
    _validate(value,low,high)
    if type(previous) is not bool:
        raise ValueError("Invalid state")
    return value>=high or (previous and value>low)
def alert_transition(value,low,high,previous=False):
    active=alert_active(value,low,high,previous)
    return "opened" if active and not previous else "closed" if previous and not active else "unchanged"
def alert_states(values,low,high,previous=False):
    result=[]
    _validate(low,low,high)
    if type(previous) is not bool:
        raise ValueError("Invalid state")
    for value in values:
        previous=alert_active(value,low,high,previous)
        result.append(previous)
    return tuple(result)
def alert_count(values,low,high,previous=False):
    return sum(alert_states(values,low,high,previous))
def alert_openings(values,low,high,previous=False):
    states=alert_states(values,low,high,previous)
    return sum(not a and b for a,b in zip((previous,)+states,states))
