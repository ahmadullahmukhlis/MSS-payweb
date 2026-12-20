from datetime import datetime,timedelta,timezone
def missed_runs(first,now,interval,*,limit=100,policy="all"):
    if first.utcoffset() is None or now.utcoffset() is None: raise ValueError("Timezone required")
    if not isinstance(interval,timedelta) or interval<=timedelta(0) or type(limit) is not int or not 1<=limit<=10000 or policy not in ("all","latest","skip"): raise ValueError("Invalid policy")
    first,now=first.astimezone(timezone.utc),now.astimezone(timezone.utc)
    if first>now or policy=="skip": return ()
    count=(now-first)//interval+1
    if policy=="latest": return (first+(count-1)*interval,)
    return tuple(first+i*interval for i in range(min(count,limit)))
