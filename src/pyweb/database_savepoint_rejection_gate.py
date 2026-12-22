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

def rejection_ratio_policy(maximum,*,minimum_accepted=0,limit=100):
    from fractions import Fraction
    if type(maximum) not in (int,float,Fraction) or not 0<=maximum<=1 or type(limit) is not int or not 1<=limit<=1000 or type(minimum_accepted) is not int or not 0<=minimum_accepted<=limit:raise ValueError("Invalid rejection policy")
    return {"maximum":Fraction(str(maximum)),"minimum_accepted":minimum_accepted,"limit":limit}

def rejection_ratio_report(report,policy):
    from fractions import Fraction
    policy=rejection_ratio_policy(**policy)
    total=report.accepted+report.rejected
    if any(type(v) is not int or v<0 for v in (report.accepted,report.rejected)) or total>policy["limit"]:raise ValueError("Invalid report")
    ratio=Fraction(report.rejected,total) if total else Fraction(0)
    return {"accepted":report.accepted,"rejected":report.rejected,"ratio":ratio,"ready":ratio<=policy["maximum"] and report.accepted>=policy["minimum_accepted"]}

def rejection_ratio_require(report,policy):
    if not rejection_ratio_report(report,policy)["ready"]:raise BatchRejected(report)
    return report

def ratio_gated_batch(session,items,handler,policy):
    policy=rejection_ratio_policy(**policy)
    if not callable(handler) or not session.in_transaction():raise RuntimeError("Transaction and handler required")
    with session.begin_nested():
        report=gated_batch(session,items,handler,limit=policy["limit"],max_rejected=policy["limit"])
        return rejection_ratio_require(report,policy)

def ratio_gated_transaction(db,items,handler,policy):
    with db.transaction() as session:return ratio_gated_batch(session,items,handler,policy)

def ratio_batch_authorized(session,items,handler,policy,*,actor,authorize):
    from .orm_tools import sync_call
    from itertools import islice
    policy=rejection_ratio_policy(**policy);rows=tuple(islice(items,policy["limit"]+1))
    if len(rows)>policy["limit"]:raise ValueError("Item budget exceeded")
    if actor is None or not callable(authorize) or any(sync_call(authorize,actor,item) is not True for item in rows):raise PermissionError("Batch denied")
    return ratio_gated_batch(session,rows,handler,policy)

def rejection_indices(report):
    return tuple(i for i,accepted in report.rows if not accepted)

def acceptance_indices(report):
    return tuple(i for i,accepted in report.rows if accepted)

def rejection_retry_items(items,report):
    if not isinstance(items,(list,tuple)) or len(items)!=len(report.rows) or tuple(i for i,_ in report.rows)!=tuple(range(len(items))):raise ValueError("Inventory changed")
    return tuple(items[i] for i in rejection_indices(report))

def rejection_public_document(report,policy):
    row=rejection_ratio_report(report,policy)
    return {**row,"ratio":str(row["ratio"]),"rejected_indices":rejection_indices(report)}
