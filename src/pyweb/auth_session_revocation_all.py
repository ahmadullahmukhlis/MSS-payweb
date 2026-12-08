from sqlalchemy import delete
from .auth import Token
from .security import BrowserSession

def revoke_all(session,user_id):
    if type(user_id) is not int or user_id<1:raise ValueError("Invalid user identity")
    tokens=session.execute(delete(Token).where(Token.user_id==user_id)).rowcount
    sessions=session.execute(delete(BrowserSession).where(BrowserSession.user_id==user_id)).rowcount
    return {"tokens":tokens,"sessions":sessions}
