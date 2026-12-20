def _timeline(created,started=None,finished=None):
    for value in (created,started,finished):
        if value is not None and (type(value) is not int or not 0<=value<2**63):
            raise ValueError("Invalid timestamp")
    if created is None or (started is not None and started<created) or (finished is not None and (started is None or finished<started)):
        raise ValueError("Invalid lifecycle")
def wait_time(created,started):
    _timeline(created,started)
    return started-created if started is not None else None
def execution_time(created,started,finished):
    _timeline(created,started,finished)
    return finished-started if finished is not None else None
def turnaround_time(created,started,finished):
    _timeline(created,started,finished)
    return finished-created if finished is not None else None
def lifecycle_state(created,started=None,finished=None):
    _timeline(created,started,finished)
    return "finished" if finished is not None else "running" if started is not None else "pending"
def pending_age(created,now):
    _timeline(created,now)
    if now is None:
        raise ValueError("Missing current time")
    return now-created
