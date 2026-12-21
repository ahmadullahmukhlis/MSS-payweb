from datetime import datetime,timedelta,timezone
def missed_runs(first,now,interval,*,limit=100,policy="all"):
    if first.utcoffset() is None or now.utcoffset() is None: raise ValueError("Timezone required")
    if not isinstance(interval,timedelta) or interval<=timedelta(0) or type(limit) is not int or not 1<=limit<=10000 or policy not in ("all","latest","skip"): raise ValueError("Invalid policy")
    first,now=first.astimezone(timezone.utc),now.astimezone(timezone.utc)
    if first>now or policy=="skip": return ()
    count=(now-first)//interval+1
    if policy=="latest": return (first+(count-1)*interval,)
    return tuple(first+i*interval for i in range(min(count,limit)))


def backlog_count(first,now,interval):
    missed_runs(first,now,interval,limit=1)
    first,now=first.astimezone(timezone.utc),now.astimezone(timezone.utc)
    return max(0,(now-first)//interval+1)


def latest_due(first,now,interval):
    runs=missed_runs(first,now,interval,policy='latest')
    return runs[0] if runs else None


def next_due(first,now,interval):
    count=backlog_count(first,now,interval)
    return first.astimezone(timezone.utc)+count*interval


def backlog_plan(first,now,interval,*,limit=100,policy='all'):
    runs=missed_runs(first,now,interval,limit=limit,policy=policy)
    total=backlog_count(first,now,interval)
    return {'runs':runs,'due':total,'remaining':total-len(runs) if policy=='all' else 0,'skipped':total-len(runs) if policy!='all' else 0,'next':next_due(first,now,interval)}


def backlog_cursor(first,now,interval,*,limit=100):
    runs=missed_runs(first,now,interval,limit=limit)
    return runs[-1]+interval if runs else first.astimezone(timezone.utc)


def backlog_age(first,now,interval):
    if not backlog_count(first,now,interval): return timedelta(0)
    return now.astimezone(timezone.utc)-first.astimezone(timezone.utc)


def recent_due(first,now,interval,*,limit=100):
    missed_runs(first,now,interval,limit=limit)
    count=backlog_count(first,now,interval)
    return tuple(first.astimezone(timezone.utc)+i*interval for i in range(max(0,count-limit),count))


def due_within(first,now,interval,window,*,limit=100):
    if not isinstance(window,timedelta) or window<timedelta(0): raise ValueError('Invalid window')
    missed_runs(first,now,interval,limit=limit)
    first,now=first.astimezone(timezone.utc),now.astimezone(timezone.utc)
    cutoff=now-window
    skip=max(0,-((first-cutoff)//interval))
    return missed_runs(first+skip*interval,now,interval,limit=limit)


def backlog_batches(first,now,interval,*,batch_size=10,limit=100):
    if type(batch_size) is not int or not 1<=batch_size<=1000: raise ValueError('Invalid batch size')
    runs=missed_runs(first,now,interval,limit=limit)
    return tuple(runs[i:i+batch_size] for i in range(0,len(runs),batch_size))


def backlog_is_overdue(first,now,interval,threshold):
    if not isinstance(threshold,timedelta) or threshold<timedelta(0): raise ValueError('Invalid threshold')
    return bool(backlog_count(first,now,interval)) and backlog_age(first,now,interval)>=threshold

def backlog_has_due(first,now,interval):
    return backlog_count(first,now,interval)>0

def backlog_oldest(first,now,interval):
    rows=missed_runs(first,now,interval,limit=1)
    return rows[0] if rows else None

def backlog_lateness(first,now,interval):
    due=latest_due(first,now,interval)
    return None if due is None else now.astimezone(timezone.utc)-due

def backlog_require_limit(first,now,interval,*,maximum):
    if type(maximum) is not int or maximum<0: raise ValueError('Invalid maximum')
    count=backlog_count(first,now,interval)
    if count>maximum: raise RuntimeError('Backlog exceeds limit')
    return count

def backlog_remaining_after(first,now,interval,processed):
    count=backlog_count(first,now,interval)
    if type(processed) is not int or not 0<=processed<=count: raise ValueError('Invalid progress')
    return count-processed

def backlog_resume_at(first,now,interval,processed):
    backlog_remaining_after(first,now,interval,processed)
    return first.astimezone(timezone.utc)+processed*interval

def backlog_completion_fraction(first,now,interval,processed):
    from fractions import Fraction
    remaining=backlog_remaining_after(first,now,interval,processed)
    return Fraction(processed,processed+remaining) if processed+remaining else None

def backlog_next_wait(first,now,interval):
    return next_due(first,now,interval)-now.astimezone(timezone.utc)

def backlog_batch_count(first,now,interval,*,batch_size):
    if type(batch_size) is not int or not 1<=batch_size<=1000: raise ValueError('Invalid batch size')
    return -(-backlog_count(first,now,interval)//batch_size)

def backlog_recovery_report(first,now,interval,*,limit=100):
    plan=backlog_plan(first,now,interval,limit=limit)
    return {**plan,'resume':backlog_cursor(first,now,interval,limit=limit),'oldest_age':backlog_age(first,now,interval)}
