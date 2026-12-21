from datetime import timedelta,timezone

def aligned_run(anchor,now,interval,*,inclusive=False):
    if anchor.utcoffset() is None or now.utcoffset() is None: raise ValueError("Timezone required")
    if not isinstance(interval,timedelta) or interval<=timedelta(0): raise ValueError("Invalid interval")
    anchor,now=anchor.astimezone(timezone.utc),now.astimezone(timezone.utc)
    if now<anchor: return anchor
    count,remainder=divmod(now-anchor,interval)
    return anchor+(count+(0 if inclusive and not remainder else 1))*interval


def previous_aligned_run(anchor,now,interval,*,inclusive=False):
    """Return the previous UTC slot, or None before the first eligible slot."""
    if anchor.utcoffset() is None or now.utcoffset() is None:raise ValueError("Timezone required")
    if type(inclusive) is not bool or not isinstance(interval,timedelta) or interval<=timedelta(0):raise ValueError("Invalid interval policy")
    anchor,now=anchor.astimezone(timezone.utc),now.astimezone(timezone.utc)
    if now<anchor:return None
    count,remainder=divmod(now-anchor,interval)
    if not inclusive and not remainder:count-=1
    return anchor+count*interval if count>=0 else None

def slot_index(anchor,instant,interval):
    if anchor.utcoffset() is None or instant.utcoffset() is None or not isinstance(interval,timedelta) or interval<=timedelta(0): raise ValueError('Invalid slot policy')
    count,remainder=divmod(instant.astimezone(timezone.utc)-anchor.astimezone(timezone.utc),interval)
    if count<0 or remainder: raise ValueError('Instant not aligned')
    return count

def slot_at(anchor,index,interval):
    if anchor.utcoffset() is None or type(index) is not int or not 0<=index<=10**12 or not isinstance(interval,timedelta) or interval<=timedelta(0): raise ValueError('Invalid slot')
    return anchor.astimezone(timezone.utc)+index*interval

def is_aligned(anchor,instant,interval):
    if anchor.utcoffset() is None or instant.utcoffset() is None or not isinstance(interval,timedelta) or interval<=timedelta(0): raise ValueError('Invalid slot policy')
    delta=instant.astimezone(timezone.utc)-anchor.astimezone(timezone.utc)
    return delta>=timedelta(0) and not delta%interval

def slots_between(anchor,start,end,interval,*,maximum=1000):
    if start.utcoffset() is None or end.utcoffset() is None or start.astimezone(timezone.utc)>end.astimezone(timezone.utc) or type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid slot range')
    first=aligned_run(anchor,start,interval,inclusive=True);end=end.astimezone(timezone.utc)
    count=max(0,(end-first)//interval+1)
    if count>maximum: raise ValueError('Slot budget exceeded')
    return tuple(first+i*interval for i in range(count))

def slots_count(anchor,start,end,interval):
    if start.utcoffset() is None or end.utcoffset() is None or start.astimezone(timezone.utc)>end.astimezone(timezone.utc): raise ValueError('Invalid range')
    first=aligned_run(anchor,start,interval,inclusive=True)
    return max(0,(end.astimezone(timezone.utc)-first)//interval+1)

def seconds_until_slot(anchor,now,interval,*,inclusive=False):
    if type(inclusive) is not bool: raise ValueError('Invalid boundary')
    return (aligned_run(anchor,now,interval,inclusive=inclusive)-now.astimezone(timezone.utc)).total_seconds()

def elapsed_since_slot(anchor,now,interval):
    previous=previous_aligned_run(anchor,now,interval,inclusive=True)
    return None if previous is None else (now.astimezone(timezone.utc)-previous).total_seconds()

def nearest_slot(anchor,now,interval):
    prior=previous_aligned_run(anchor,now,interval,inclusive=True);following=aligned_run(anchor,now,interval,inclusive=True)
    return following if prior is None or following-now.astimezone(timezone.utc)<now.astimezone(timezone.utc)-prior else prior

def next_slots(anchor,now,interval,count,*,inclusive=False):
    if type(count) is not int or not 0<=count<=10000 or type(inclusive) is not bool: raise ValueError('Invalid count')
    first=aligned_run(anchor,now,interval,inclusive=inclusive)
    return tuple(first+i*interval for i in range(count))

def alignment_report(anchor,now,interval):
    return {'aligned':is_aligned(anchor,now,interval),'previous':previous_aligned_run(anchor,now,interval,inclusive=True),'next':aligned_run(anchor,now,interval),'seconds_until_next':seconds_until_slot(anchor,now,interval)}
