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

def aligned_slot_bounds(anchor,start,end,interval):
    count=slots_count(anchor,start,end,interval)
    if not count: return None
    first=aligned_run(anchor,start,interval,inclusive=True)
    return slot_index(anchor,first,interval),slot_index(anchor,first,interval)+count-1

def aligned_slot_pages(anchor,start,end,interval,*,page_size=100,maximum=10000):
    if type(page_size) is not int or not 1<=page_size<=1000: raise ValueError('Invalid page size')
    rows=slots_between(anchor,start,end,interval,maximum=maximum)
    return tuple(rows[i:i+page_size] for i in range(0,len(rows),page_size))

def aligned_slot_select(anchor,indices,interval,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(indices,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many indices')
    return tuple(slot_at(anchor,i,interval) for i in rows)

def aligned_slot_require(anchor,instants,interval,*,maximum=1000):
    from itertools import islice
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    rows=tuple(islice(instants,maximum+1))
    if len(rows)>maximum: raise ValueError('Too many instants')
    return tuple(slot_index(anchor,v,interval) for v in rows)

def aligned_slot_missing(anchor,start,end,interval,observed,*,maximum=1000):
    rows=slots_between(anchor,start,end,interval,maximum=maximum);indices=aligned_slot_require(anchor,observed,interval,maximum=maximum);seen=set(indices)
    return tuple(v for v in rows if slot_index(anchor,v,interval) not in seen)

def aligned_slot_drift(anchor,instant,interval):
    near=nearest_slot(anchor,instant,interval)
    return (instant.astimezone(timezone.utc)-near).total_seconds()

def aligned_slot_within_tolerance(anchor,instant,interval,*,seconds):
    from math import isfinite
    if type(seconds) not in (int,float) or not isfinite(seconds) or seconds<0: raise ValueError('Invalid tolerance')
    return abs(aligned_slot_drift(anchor,instant,interval))<=seconds

def aligned_slot_deadline(anchor,now,interval,deadline):
    if deadline.utcoffset() is None: raise ValueError('Timezone required')
    value=aligned_run(anchor,now,interval)
    return value if value<=deadline.astimezone(timezone.utc) else None

def aligned_slot_budget_report(anchor,start,end,interval,*,maximum):
    if type(maximum) is not int or not 1<=maximum<=10000: raise ValueError('Invalid budget')
    count=slots_count(anchor,start,end,interval)
    return {'count':count,'maximum':maximum,'remaining':max(0,maximum-count),'within_budget':count<=maximum}

def aligned_slot_observation_report(anchor,start,end,interval,observed,*,maximum=1000):
    rows=slots_between(anchor,start,end,interval,maximum=maximum);expected={slot_index(anchor,v,interval) for v in rows};actual=set(aligned_slot_require(anchor,observed,interval,maximum=maximum))
    return {'expected':len(expected),'observed':len(expected&actual),'missing':tuple(sorted(expected-actual)),'outside':tuple(sorted(actual-expected))}

def slot_checkpoint(anchor,interval,index):
    return {'anchor':anchor.astimezone(timezone.utc).isoformat(),'interval_us':interval//timedelta(microseconds=1),'index':slot_index(anchor,slot_at(anchor,index,interval),interval)}

def slot_checkpoint_read(document):
    from datetime import datetime
    if not isinstance(document,dict) or set(document)!={'anchor','interval_us','index'} or type(document['interval_us']) is not int or document['interval_us']<1: raise ValueError('Invalid checkpoint')
    anchor=datetime.fromisoformat(document['anchor']);interval=timedelta(microseconds=document['interval_us'])
    slot_at(anchor,document['index'],interval)
    return anchor,interval,document['index']

def slot_checkpoint_advance(document,instant):
    anchor,interval,index=slot_checkpoint_read(document);next_index=slot_index(anchor,instant,interval)
    if next_index!=index+1: raise ValueError('Slot gap')
    return slot_checkpoint(anchor,interval,next_index)

def slot_checkpoint_pending(document,now,*,maximum=1000):
    anchor,interval,index=slot_checkpoint_read(document);start=slot_at(anchor,index+1,interval)
    if now.utcoffset() is None: raise ValueError('Timezone required')
    if now<start:return ()
    return slots_between(anchor,start,now,interval,maximum=maximum)

def slot_checkpoint_lag(document,now):
    anchor,interval,index=slot_checkpoint_read(document);last=previous_aligned_run(anchor,now,interval,inclusive=True)
    return max(0,slot_index(anchor,last,interval)-index) if last else 0

def slot_checkpoint_report(document,now):
    anchor,interval,index=slot_checkpoint_read(document)
    return {'index':index,'lag':slot_checkpoint_lag(document,now),'next':slot_at(anchor,index+1,interval)}

def slot_checkpoint_require_current(document,now):
    if slot_checkpoint_lag(document,now):raise RuntimeError('Slot replay pending')
    return document

def slot_checkpoint_digest(document):
    import hashlib,json
    anchor,interval,index=slot_checkpoint_read(document)
    return hashlib.sha256(json.dumps(slot_checkpoint(anchor,interval,index),sort_keys=True).encode()).hexdigest()

def slot_checkpoint_require_digest(document,expected):
    import hmac
    if not isinstance(expected,str) or not hmac.compare_digest(slot_checkpoint_digest(document),expected):raise ValueError('Checkpoint mismatch')
    return document

def slot_checkpoint_replay(document,now,handler,save,*,maximum=1000):
    from .orm_tools import sync_call
    if not callable(handler) or not callable(save):raise TypeError('Expected callbacks')
    for instant in slot_checkpoint_pending(document,now,maximum=maximum):
        sync_call(handler,instant);document=slot_checkpoint_advance(document,instant);sync_call(save,document)
    return document


async def slot_checkpoint_replay_async(document,now,handler,save,*,maximum=1000):
    """Replay ordered pending slots, advancing only after handler success.

    A failed persistence callback leaves external delivery ambiguous; callers
    must supply idempotent handlers and durable checkpoint storage.
    """
    from inspect import isawaitable
    if not callable(handler) or not callable(save):raise TypeError("Expected callbacks")
    for instant in slot_checkpoint_pending(document,now,maximum=maximum):
        result=handler(instant)
        if isawaitable(result):await result
        updated=slot_checkpoint_advance(document,instant)
        result=save(dict(updated))
        if isawaitable(result):await result
        document=updated
    return document
