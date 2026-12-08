import time
from sqlalchemy import select,delete
from .auth import Token

def prune_tokens(db,*,limit=500,clock=time.time):
    if type(limit) is not int or not 1<=limit<=5000:raise ValueError("Invalid cleanup limit")
    now=int(clock())
    with db.transaction() as s:
        ids=list(s.scalars(select(Token.digest).where(Token.expires<=now).order_by(Token.expires,Token.digest).limit(limit)))
        if not ids:return 0
        return s.execute(delete(Token).where(Token.digest.in_(ids),Token.expires<=now)).rowcount
