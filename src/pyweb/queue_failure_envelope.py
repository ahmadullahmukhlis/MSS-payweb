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
