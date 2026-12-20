def _count(n):
    if type(n) is not int or not 0<=n<2**63:
        raise ValueError("Invalid count")
    return n

def worker_capacity(workers,slots):
    return _count(workers)*_count(slots)

def free_slots(workers,slots,running):
    return max(0,worker_capacity(workers,slots)-_count(running))

def dispatch_count(workers,slots,running,pending):
    return min(free_slots(workers,slots,running),_count(pending))

def required_workers(jobs,slots):
    jobs,slots=_count(jobs),_count(slots)
    if not slots:
        raise ValueError("Zero slots")
    return (jobs+slots-1)//slots

def worker_utilization(workers,slots,running):
    capacity=worker_capacity(workers,slots)
    running=_count(running)
    if running>capacity:
        raise ValueError("Over capacity")
    return running/capacity if capacity else 0.0
