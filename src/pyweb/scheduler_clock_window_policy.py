from datetime import datetime,timezone

def _bounds(start_hour,end_hour,start_minute,end_minute):
    if any(type(h) is not int or not 0<=h<=23 for h in (start_hour,end_hour)) or any(type(m) is not int or not 0<=m<=59 for m in (start_minute,end_minute)):raise ValueError("Invalid window")
    start,end=start_hour*60+start_minute,end_hour*60+end_minute
    if start==end:raise ValueError("Invalid window")
    return start,end

def within_window(now,*,start_hour,end_hour,start_minute=0,end_minute=0):
    start,end=_bounds(start_hour,end_hour,start_minute,end_minute)
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Timezone-aware datetime required")
    utc=now.astimezone(timezone.utc)
    minute=utc.hour*60+utc.minute
    return start<=minute<end if start<end else minute>=start or minute<end

def windowed_task(callback,*,start_hour,end_hour,start_minute=0,end_minute=0,clock=lambda:datetime.now(timezone.utc)):
    _bounds(start_hour,end_hour,start_minute,end_minute)
    if not callable(callback) or not callable(clock):raise ValueError("Invalid callback")
    def run():
        if within_window(clock(),start_hour=start_hour,end_hour=end_hour,start_minute=start_minute,end_minute=end_minute):return callback()
    return run
