from sqlalchemy import select
from .billing import Subscription
import time
def fresh_entitlement(db,customer,*,statuses=("active","trialing"),max_age=300,now=None):
    if not isinstance(customer,str) or not customer or type(max_age) is not int or max_age<1:raise ValueError("Invalid entitlement settings")
    statuses=tuple(statuses)
    if not statuses:return False
    now=int(time.time()) if now is None else now
    with db.transaction() as s:
        statement=select(Subscription.id).where(Subscription.customer==customer,Subscription.status.in_(statuses),Subscription.event_time>=now-max_age,Subscription.event_time<=now).limit(1)
        return s.scalar(statement) is not None
