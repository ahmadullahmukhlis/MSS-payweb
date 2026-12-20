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
