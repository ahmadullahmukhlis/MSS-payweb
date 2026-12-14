"""Bounded deletion of expired standalone personal tokens."""
import time
from sqlalchemy import select,delete
from .personal_tokens import PersonalTokens,PersonalToken
def prune_personal_tokens(service,*,limit=250,now=None):
    if not isinstance(service,PersonalTokens):raise TypeError("PersonalTokens required")
    if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or stamp<0:raise ValueError("Invalid time")
    with service.db.transaction() as s:
        ids=list(s.scalars(select(PersonalToken.id).where(PersonalToken.expires<=stamp).order_by(PersonalToken.id).limit(limit+1)))
        if not ids:return {"removed":0,"more":False}
        count=s.execute(delete(PersonalToken).where(PersonalToken.id.in_(ids[:limit]),PersonalToken.expires<=stamp)).rowcount
        return {"removed":count,"more":len(ids)>limit}
