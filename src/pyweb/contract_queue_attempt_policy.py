def _counts(attempts,maximum):
    if type(attempts) is not int or type(maximum) is not int or not 0<=attempts<=maximum<=10000 or maximum==0:
        raise ValueError("Invalid attempt counters")
    return attempts,maximum

def attempts_remaining(attempts,maximum):
    a,m=_counts(attempts,maximum)
    return m-a

def can_retry(attempts,maximum):
    return attempts_remaining(attempts,maximum)>0

def next_attempt(attempts,maximum):
    if not can_retry(attempts,maximum):
        raise ValueError("Attempts exhausted")
    return attempts+1

def attempt_progress(attempts,maximum):
    a,m=_counts(attempts,maximum)
    return a/m

def attempt_status(attempts,maximum):
    return "exhausted" if not can_retry(attempts,maximum) else "available"
