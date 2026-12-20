import time
from sqlalchemy import select,delete
from .auth import Token

def prune_tokens(db,*,limit=500,clock=time.time,user_id=None,dry_run=False):
    if type(limit) is not int or not 1<=limit<=5000 or not callable(clock) or type(dry_run) is not bool or (user_id is not None and (type(user_id) is not int or not 1<=user_id<2**63)):raise ValueError("Invalid cleanup policy")
    stamp=clock()
    if type(stamp) not in (int,float) or not 0<=stamp<2**63:raise ValueError("Invalid clock")
    now=int(stamp)
    conditions=[Token.expires<=now]
    if user_id is not None:conditions.append(Token.user_id==user_id)
    with db.transaction() as s:
        ids=list(s.scalars(select(Token.digest).where(*conditions).order_by(Token.expires,Token.digest).limit(limit)))
        if dry_run:return len(ids)
        if not ids:return 0
        return s.execute(delete(Token).where(Token.digest.in_(ids),*conditions)).rowcount
