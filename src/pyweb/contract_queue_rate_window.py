def _window(now,interval):
    if type(now) is not int or now<0 or type(interval) is not int or interval<=0:
        raise ValueError("Invalid window")
    return now//interval*interval
def window_start(now,interval):
    return _window(now,interval)
def window_reset(now,interval):
    return _window(now,interval)+interval
def remaining_capacity(used,limit):
    if any(type(n) is not int or n<0 for n in (used,limit)):
        raise ValueError("Invalid capacity")
    return max(0,limit-used)
def admission_allowed(used,limit,requested=1):
    if type(requested) is not int or requested<=0:
        raise ValueError("Invalid request")
    return requested<=remaining_capacity(used,limit)
def admission_delay(now,interval,used,limit):
    reset=window_reset(now,interval)
    return 0 if admission_allowed(used,limit) else reset-now
