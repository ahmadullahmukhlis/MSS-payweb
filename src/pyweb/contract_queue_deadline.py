def _time(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid timestamp")
    return value

def job_deadline(created,timeout):
    return _time(_time(created)+_time(timeout))

def deadline_remaining(now,deadline):
    return max(0,_time(deadline)-_time(now))

def deadline_expired(now,deadline):
    return _time(now)>=_time(deadline)

def retry_fits(now,deadline,delay):
    return job_deadline(now,delay)<_time(deadline)

def deadline_lateness(now,deadline):
    return max(0,_time(now)-_time(deadline))
