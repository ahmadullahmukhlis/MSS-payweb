from datetime import datetime,timezone

def within_window(now,*,start_hour,end_hour):
    if any(type(h) is not int or not 0<=h<=23 for h in (start_hour,end_hour)) or start_hour==end_hour:raise ValueError("Invalid window")
    if not isinstance(now,datetime) or now.utcoffset() is None:raise ValueError("Timezone-aware datetime required")
    hour=now.astimezone(timezone.utc).hour
    return start_hour<=hour<end_hour if start_hour<end_hour else hour>=start_hour or hour<end_hour

def windowed_task(callback,*,start_hour,end_hour,clock=lambda:datetime.now(timezone.utc)):
    def run():
        if within_window(clock(),start_hour=start_hour,end_hour=end_hour):return callback()
    return run
