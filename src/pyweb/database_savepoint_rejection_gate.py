"""Rollback an entire attempted batch when item rejection exceeds policy."""
from dataclasses import dataclass
from .database_transaction_savepoint_batch import process_batch

@dataclass(frozen=True)
class BatchReport:
    accepted: int
    rejected: int
    rows: tuple

class BatchRejected(RuntimeError):
    def __init__(self,report):
        self.report=report
        super().__init__("Batch rejection threshold exceeded")

def gated_batch(session,items,handler,*,limit=100,max_rejected=0):
    if type(limit) is not int or not 1<=limit<=1000 or type(max_rejected) is not int or not 0<=max_rejected<=limit or not callable(handler):
        raise ValueError("Invalid rejection policy")
    if not session.in_transaction():
        raise RuntimeError("Active transaction required")
    # SQLAlchemy flushes existing pending work before the outer savepoint.
    # The savepoint covers only the attempted batch.
    with session.begin_nested():
        results=process_batch(session,items,handler,limit=limit)
        rejected=sum(not row["accepted"] for row in results)
        report=BatchReport(len(results)-rejected,rejected,tuple((row["index"],row["accepted"]) for row in results))
        if rejected>max_rejected:
            raise BatchRejected(report)
        return report
