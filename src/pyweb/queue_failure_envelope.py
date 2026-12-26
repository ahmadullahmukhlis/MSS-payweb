from dataclasses import dataclass
from datetime import datetime, timezone

@dataclass(frozen=True)
class FailureEnvelope:
    job_id: str
    attempt: int
    error_type: str
    occurred_at: datetime
    def __post_init__(self):
        if not isinstance(self.job_id,str) or not self.job_id or len(self.job_id)>128 or type(self.attempt) is not int or self.attempt<1:
            raise ValueError("Invalid job metadata")
        if not isinstance(self.error_type,str) or not self.error_type.isidentifier() or len(self.error_type)>128:
            raise ValueError("Invalid error type")
        if self.occurred_at.utcoffset() is None: raise ValueError("Timezone required")
    @classmethod
    def capture(cls, job_id, attempt, error, *, now=None):
        return cls(job_id,attempt,type(error).__name__,now or datetime.now(timezone.utc))
    def as_dict(self):
        return {"job_id":self.job_id,"attempt":self.attempt,"error_type":self.error_type,"occurred_at":self.occurred_at.astimezone(timezone.utc).isoformat()}

    @classmethod
    def from_dict(cls,value):
        if not isinstance(value,dict) or set(value)!={"job_id","attempt","error_type","occurred_at"}:raise ValueError("Invalid failure envelope")
        if not isinstance(value["occurred_at"],str) or len(value["occurred_at"])>64:raise ValueError("Invalid failure timestamp")
        return cls(value["job_id"],value["attempt"],value["error_type"],datetime.fromisoformat(value["occurred_at"]))

    def to_json(self):
        import json
        return json.dumps(self.as_dict(), separators=(",", ":"), allow_nan=False)

    @classmethod
    def from_json(cls, raw):
        from .json_serialization import load_object
        return cls.from_dict(load_object(raw, max_bytes=4096))

    def age_seconds(self, now):
        if not isinstance(now, datetime) or now.utcoffset() is None:
            raise ValueError("Aware clock required")
        return (now.astimezone(timezone.utc) - self.occurred_at.astimezone(timezone.utc)).total_seconds()

    def within_window(self, start, end):
        if any(not isinstance(t, datetime) or t.utcoffset() is None for t in (start,end)) or start.astimezone(timezone.utc) > end.astimezone(timezone.utc):
            raise ValueError("Invalid time window")
        return start.astimezone(timezone.utc) <= self.occurred_at.astimezone(timezone.utc) < end.astimezone(timezone.utc)

    def is_exhausted(self, maximum):
        if type(maximum) is not int or maximum < 1:
            raise ValueError("Invalid attempt limit")
        return self.attempt >= maximum

    def matches(self, *, job_id=None, error_type=None):
        return (job_id is None or self.job_id == job_id) and (error_type is None or self.error_type == error_type)

def _failures(rows, maximum):
    from itertools import islice
    if type(maximum) is not int or not 1 <= maximum <= 10000:
        raise ValueError("Invalid failure budget")
    rows = tuple(islice(rows, maximum+1))
    if len(rows) > maximum or any(not isinstance(r, FailureEnvelope) for r in rows):
        raise ValueError("Invalid failure inventory")
    return rows

def latest_failures(rows, *, maximum=1000):
    result = {}
    for row in _failures(rows, maximum):
        previous = result.get(row.job_id)
        if previous is None or (row.occurred_at.astimezone(timezone.utc),row.attempt) > (previous.occurred_at.astimezone(timezone.utc),previous.attempt):
            result[row.job_id] = row
    return result

def failure_counts(rows, *, maximum=1000):
    from collections import Counter
    return dict(Counter(r.error_type for r in _failures(rows, maximum)))

def exhausted_jobs(rows, attempts, *, maximum=1000):
    if type(attempts) is not int or attempts < 1:
        raise ValueError("Invalid attempt limit")
    return tuple(k for k,v in latest_failures(rows, maximum=maximum).items() if v.is_exhausted(attempts))

def failure_window(rows, start, end, *, maximum=1000):
    if any(not isinstance(t, datetime) or t.utcoffset() is None for t in (start,end)) or start.astimezone(timezone.utc) > end.astimezone(timezone.utc):
        raise ValueError("Invalid time window")
    return tuple(r for r in _failures(rows, maximum) if r.within_window(start,end))

def failure_history(rows,*,maximum=1000):
    groups={}
    for row in _failures(rows,maximum): groups.setdefault(row.job_id,[]).append(row)
    return {k:tuple(sorted(v,key=lambda r:(r.occurred_at.astimezone(timezone.utc),r.attempt))) for k,v in groups.items()}

def failure_documents(rows,*,maximum=1000):
    return tuple(r.as_dict() for r in _failures(rows,maximum))

def failure_from_documents(documents,*,maximum=1000):
    return _failures((FailureEnvelope.from_dict(v) for v in documents),maximum)

def failure_attempt_counts(rows,*,maximum=1000):
    return {k:len({r.attempt for r in v}) for k,v in failure_history(rows,maximum=maximum).items()}

def failure_retry_candidates(rows,attempts,*,maximum=1000):
    if type(attempts) is not int or attempts<1: raise ValueError("Invalid attempt limit")
    return tuple(k for k,v in latest_failures(rows,maximum=maximum).items() if not v.is_exhausted(attempts))

def failure_retry_schedule(rows,attempts,now,*,base_seconds=1,max_seconds=3600,maximum=1000):
    from datetime import timedelta
    if not isinstance(now,datetime) or now.utcoffset() is None or type(base_seconds) is not int or type(max_seconds) is not int or not 1<=base_seconds<=max_seconds<=86400: raise ValueError("Invalid retry schedule")
    candidates=latest_failures(rows,maximum=maximum)
    selected=failure_retry_candidates(candidates.values(),attempts,maximum=maximum)
    return {k:max(now.astimezone(timezone.utc),candidates[k].occurred_at.astimezone(timezone.utc)+timedelta(seconds=min(max_seconds,base_seconds*2**min(20,candidates[k].attempt-1)))) for k in selected}

def failure_by_error(rows,error_type,*,maximum=1000):
    if not isinstance(error_type,str) or not error_type.isidentifier(): raise ValueError("Invalid error type")
    return tuple(r for r in _failures(rows,maximum) if r.error_type==error_type)

def failure_report(rows,attempts,*,maximum=1000):
    rows=_failures(rows,maximum)
    return {"failures":len(rows),"jobs":len(latest_failures(rows,maximum=maximum)),"errors":failure_counts(rows,maximum=maximum),"exhausted":exhausted_jobs(rows,attempts,maximum=maximum)}

def failure_age_report(rows,now,*,maximum=1000):
    return {k:v.age_seconds(now) for k,v in latest_failures(rows,maximum=maximum).items()}

def failure_retry_authorized(rows,attempts,*,actor,authorize,maximum=1000):
    if actor is None or not callable(authorize): raise PermissionError("Retry denied")
    candidates=failure_retry_candidates(rows,attempts,maximum=maximum)
    if any(authorize(actor,k) is not True for k in candidates): raise PermissionError("Retry denied")
    return candidates

def failure_attempt_index(rows,*,maximum=1000):
    result={}
    for row in _failures(rows,maximum):
        key=(row.job_id,row.attempt)
        if key in result: raise ValueError('Duplicate failure attempt')
        result[key]=row
    return result

def failure_attempt_gaps(rows,*,maximum=1000):
    index=failure_attempt_index(rows,maximum=maximum);groups={}
    for job,attempt in index: groups.setdefault(job,[]).append(attempt)
    return {k:tuple((a+1,b-1) for a,b in zip(sorted(v),sorted(v)[1:]) if b>a+1) for k,v in groups.items()}

def failure_require_monotonic(rows,*,maximum=1000):
    rows=tuple(failure_attempt_index(rows,maximum=maximum).values());groups=failure_history(rows,maximum=maximum)
    if any(a.attempt>=b.attempt for v in groups.values() for a,b in zip(v,v[1:])): raise ValueError('Out-of-order attempts')
    return rows

def failure_first_by_job(rows,*,maximum=1000):
    return {k:v[0] for k,v in failure_history(rows,maximum=maximum).items()}

def failure_span_seconds(rows,*,maximum=1000):
    return {k:(v[-1].occurred_at.astimezone(timezone.utc)-v[0].occurred_at.astimezone(timezone.utc)).total_seconds() for k,v in failure_history(rows,maximum=maximum).items()}

def failure_error_transitions(rows,*,maximum=1000):
    return {k:tuple((a.error_type,b.error_type) for a,b in zip(v,v[1:]) if a.error_type!=b.error_type) for k,v in failure_history(rows,maximum=maximum).items()}

def failure_retry_allowlist(rows,attempts,errors,*,maximum=1000):
    if not isinstance(errors,(list,tuple)) or len(errors)>100 or any(not isinstance(v,str) or not v.isidentifier() for v in errors): raise ValueError('Invalid retry errors')
    latest=latest_failures(rows,maximum=maximum)
    return tuple(k for k in failure_retry_candidates(latest.values(),attempts,maximum=maximum) if latest[k].error_type in errors)

def failure_require_retry_allowed(rows,job,attempts,errors,*,maximum=1000):
    if job not in failure_retry_allowlist(rows,attempts,errors,maximum=maximum): raise PermissionError('Retry policy denied')
    return job

def failure_history_digest(rows,*,maximum=1000):
    import hashlib,json
    index=failure_attempt_index(rows,maximum=maximum)
    return hashlib.sha256(json.dumps([index[k].as_dict() for k in sorted(index)],sort_keys=True,separators=(',',':')).encode()).hexdigest()

def failure_history_audit(rows,attempts,*,maximum=1000):
    rows=failure_require_monotonic(rows,maximum=maximum)
    return {**failure_report(rows,attempts,maximum=maximum),'gaps':failure_attempt_gaps(rows,maximum=maximum),'digest':failure_history_digest(rows,maximum=maximum)}


def failure_cohort_report(rows,start,end,*,maximum=1000):
    """Count failure events, distinct jobs and error types in a half-open interval."""
    selected=failure_window(rows,start,end,maximum=maximum)
    return {"events":len(selected),"jobs":len({row.job_id for row in selected}),
            "errors":failure_counts(selected,maximum=maximum)}


def failure_cohort_compare(rows,before_start,before_end,after_start,after_end,*,maximum=1000):
    """Compare non-overlapping failure windows of equal elapsed duration."""
    rows=_failures(rows,maximum)
    before=failure_cohort_report(rows,before_start,before_end,maximum=maximum)
    after=failure_cohort_report(rows,after_start,after_end,maximum=maximum)
    a,b,c,d=(v.astimezone(timezone.utc) for v in (before_start,before_end,after_start,after_end))
    if not a<b<=c<d or b-a!=d-c:
        raise ValueError("Expected equal non-overlapping windows")
    keys=tuple(dict.fromkeys((*before["errors"],*after["errors"])))
    return {"before":before,"after":after,"event_delta":after["events"]-before["events"],
            "job_delta":after["jobs"]-before["jobs"],
            "error_deltas":{k:after["errors"].get(k,0)-before["errors"].get(k,0) for k in keys}}
