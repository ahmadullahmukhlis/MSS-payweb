from sqlalchemy import select
from .security import BrowserSession

def session_count(auth,user_id):
    from sqlalchemy import func
    import time
    with auth.db.transaction() as s:
        return s.scalar(select(func.count()).select_from(BrowserSession).where(BrowserSession.user_id==user_id,BrowserSession.expires>int(time.time())))
