def _counter(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid counter")
    return value

def counter_delta(before,after):
    before,after=_counter(before),_counter(after)
    if after<before:
        raise ValueError("Counter reset")
    return after-before

def counter_reset(before,after):
    return _counter(after)<_counter(before)

def reset_aware_delta(before,after):
    return _counter(after) if counter_reset(before,after) else counter_delta(before,after)

def counter_rate(before,after,seconds):
    if type(seconds) not in (float,int) or not 0<seconds<=1e12:
        raise ValueError("Invalid duration")
    return counter_delta(before,after)/seconds

def counter_total(values):
    return _counter(sum(_counter(v) for v in values))
