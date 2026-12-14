"""Evaluate operational alerts against existing durable queue history."""
from dataclasses import dataclass
from .queue_history import history

@dataclass(frozen=True)
class AlertPolicy:
    minimum_attempts: int = 20
    failure_percent: int = 10
    retry_percent: int = 25
    max_average_runtime_ms: int = 30000
    def __post_init__(self):
        for name, low, high in (("minimum_attempts",1,100000000),("failure_percent",1,100),
            ("retry_percent",1,100),("max_average_runtime_ms",1,86400000)):
            value=getattr(self,name)
            if type(value) is not int or not low<=value<=high:
                raise ValueError(f"Invalid {name}")

def evaluate(report, policy=AlertPolicy()):
    points=report["points"]
    totals={k:sum(p[k] for p in points) for k in ("done","failed","retried")}
    attempts=sum(totals.values())
    alerts=[]
    if attempts>=policy.minimum_attempts:
        if totals["failed"]*100>=attempts*policy.failure_percent:
            alerts.append("failure-rate")
        if totals["retried"]*100>=attempts*policy.retry_percent:
            alerts.append("retry-rate")
        average=report.get("average_runtime_ms")
        if average is not None and average>=policy.max_average_runtime_ms:
            alerts.append("average-runtime")
    return {"attempts":attempts,"totals":totals,"alerts":alerts,
            "sufficient_samples":attempts>=policy.minimum_attempts}

def inspect_queue(db, *, minutes=60, policy=AlertPolicy()):
    return evaluate(history(db,minutes=minutes),policy)
