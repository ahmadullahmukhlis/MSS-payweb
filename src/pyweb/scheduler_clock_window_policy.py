from datetime import datetime,timezone
from zoneinfo import ZoneInfo

def _policy(start_hour,end_hour,start_minute,end_minute,zone):
    if any(type(h) is not int or not 0<=h<=23 for h in (start_hour,end_hour)) or any(type(m) is not int or not 0<=m<=59 for m in (start_minute,end_minute)):raise ValueError("Invalid window")
    start,end=start_hour*60+start_minute,end_hour*60+end_minute
    if start==end:raise ValueError("Invalid window")
    if not isinstance(zone,str) or not 1<=len(zone)<=128:raise ValueError("Invalid timezone")
    return start,end,ZoneInfo(zone)

def within_window(now,*,start_hour,end_hour,start_minute=0,end_minute=0,zone="UTC"):
    start,end,tz=_policy(start_hour,end_hour,start_minute,end_minute,zone)
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Timezone-aware datetime required")
    local=now.astimezone(tz)
    minute=local.hour*60+local.minute
    return start<=minute<end if start<end else minute>=start or minute<end

def windowed_task(callback,*,start_hour,end_hour,start_minute=0,end_minute=0,zone="UTC",clock=lambda:datetime.now(timezone.utc)):
    if not callable(callback) or not callable(clock):raise ValueError("Invalid task")
    policy=dict(start_hour=start_hour,end_hour=end_hour,start_minute=start_minute,end_minute=end_minute,zone=zone)
    _policy(**policy)
    def run():
        if within_window(clock(),**policy):return callback()
    return run
