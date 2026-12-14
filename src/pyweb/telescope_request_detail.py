"""Join a diagnostic request to bounded correlated event metadata."""
import re
from sqlalchemy import select
from .request_diagnostics import RequestEntry
from .telescope_trace import TraceReader

def request_detail(db,actor,correlation,authorize,*,after=0,limit=100):
    if not isinstance(correlation,str) or not re.fullmatch(r"[a-f0-9]{32}",correlation):
        raise ValueError("Invalid correlation")
    if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
        raise ValueError("Invalid pagination")
    if actor is None or not callable(authorize) or authorize(actor,correlation) is not True:
        raise PermissionError("Request detail denied")
    with db.transaction() as s:
        row=s.scalar(select(RequestEntry).where(RequestEntry.request_id==correlation))
        request=None if row is None else {key:getattr(row,key) for key in
            ("request_id","route","method","status","duration_ms","queries","incomplete","recorded")}
    # Reuse the established trace reader; the caller already passed the same correlation policy.
    trace=TraceReader(db,lambda user,identifier:user is actor and identifier==correlation).get(actor,correlation,limit=limit,after=after)
    return {"request":request,**trace}
