def _period(start,end,interval):
    if any(type(v) is not int for v in (start,end,interval)) or start>end or interval<=0:
        raise ValueError("Invalid period")
    return (end-start)//interval

def elapsed_slots(start,end,interval):
    return _period(start,end,interval)

def last_elapsed_slot(start,end,interval):
    return start+_period(start,end,interval)*interval

def next_elapsed_slot(start,end,interval):
    return last_elapsed_slot(start,end,interval)+interval

def slot_remainder(start,end,interval):
    return end-last_elapsed_slot(start,end,interval)

def missed_slots(start,end,interval,completed):
    count=_period(start,end,interval)
    if type(completed) is not int or not 0<=completed<=count:
        raise ValueError("Invalid completed slots")
    return count-completed
