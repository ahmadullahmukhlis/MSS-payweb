from sqlalchemy import select
from .billing import BillingEvent
def event_inventory(db,*,after="",limit=100,kind=None):
    if type(limit) is not int or not 1<=limit<=500 or not isinstance(after,str) or len(after)>255:raise ValueError("Invalid page")
    statement=select(BillingEvent).where(BillingEvent.id>after)
    if kind is not None:statement=statement.where(BillingEvent.kind==kind)
    with db.transaction() as s:
        rows=list(s.scalars(statement.order_by(BillingEvent.id).limit(limit+1)))
        items=[{"id":row.id,"kind":row.kind,"created":row.created} for row in rows[:limit]]
    return {"items":items,"next_cursor":items[-1]["id"] if len(rows)>limit else None}
