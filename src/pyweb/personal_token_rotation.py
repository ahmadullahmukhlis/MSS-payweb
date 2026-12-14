"""Rotate an active personal credential without expanding abilities or expiry."""
import json,re,secrets,time
from sqlalchemy import select,update
from .personal_tokens import PersonalTokens,PersonalToken
from .security import digest
def rotate_token(service,user,identity):
    if not isinstance(service,PersonalTokens):raise TypeError("PersonalTokens required")
    if not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):raise ValueError("Invalid token ID")
    owner=user.get("id") if isinstance(user,dict) else None
    if type(owner) is not int or owner<=0:raise PermissionError("Rotation denied")
    stamp=int(time.time())
    with service.db.transaction() as s:
        row=s.scalar(select(PersonalToken).where(PersonalToken.id==identity,PersonalToken.owner==owner,PersonalToken.expires>stamp))
        if row is None:raise PermissionError("Rotation denied")
        values=json.loads(row.abilities)
        if not isinstance(values,list) or any(not isinstance(a,str) for a in values):raise PermissionError("Rotation denied")
        allowed=frozenset(values)&service.allowed
        if not allowed or service.authorize(user,"rotate",allowed) is not True:raise PermissionError("Rotation denied")
        token="personal_"+secrets.token_urlsafe(32)
        changed=s.execute(update(PersonalToken).where(PersonalToken.id==identity,PersonalToken.owner==owner,PersonalToken.digest==row.digest,PersonalToken.expires>stamp).values(
            digest=digest(token),abilities=json.dumps(sorted(allowed)),last_used=None)).rowcount
        if changed!=1:raise PermissionError("Rotation unavailable")
        return {"id":identity,"token":token,"expires":row.expires}
