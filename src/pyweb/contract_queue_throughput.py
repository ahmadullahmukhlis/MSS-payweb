import math

def _count(value):
    if type(value) is not int or not 0<=value<2**63:
        raise ValueError("Invalid count")
    return value

def job_rate(completed,seconds):
    if type(seconds) not in (int,float) or not 0<seconds<=1e12:
        raise ValueError("Invalid duration")
    return _count(completed)/seconds

def net_drain_rate(completed,arrived,seconds):
    return job_rate(completed,seconds)-job_rate(arrived,seconds)

def drain_seconds(backlog,completed,arrived,seconds):
    backlog=_count(backlog)
    rate=net_drain_rate(completed,arrived,seconds)
    return 0 if backlog==0 else math.ceil(backlog/rate) if rate>0 else None

def projected_backlog(backlog,arrived,completed):
    return max(0,_count(backlog)+_count(arrived)-_count(completed))

def backlog_growing(arrived,completed):
    return _count(arrived)>_count(completed)
