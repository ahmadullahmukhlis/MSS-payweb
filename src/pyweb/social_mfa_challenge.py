import secrets,time
from sqlalchemy import String,Integer,ForeignKey,delete
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model
from .security import digest
from .accounts import AccountState

class SocialMFAChallenge(Model):
    __tablename__="pyweb_social_mfa_challenges"
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"))
    browser:Mapped[str]=mapped_column(String(64))
    expires:Mapped[int]=mapped_column(Integer)

def issue(session,user_id,browser,*,ttl=180):
    if not isinstance(browser,str) or len(browser)<32 or type(ttl) is not int or not 1<=ttl<=300:raise ValueError("Invalid challenge")
    account=session.get(AccountState,user_id)
    if account is None or not account.mfa_secret:raise ValueError("MFA not enabled")
    raw=secrets.token_urlsafe(32)
    session.add(SocialMFAChallenge(digest=digest(raw),user_id=user_id,browser=digest(browser),expires=int(time.time())+ttl))
    return raw

def complete(session,accounts,raw,browser,code,*,recovery_code=None):
    import hmac
    row=session.get(SocialMFAChallenge,digest(raw))
    if row is None or row.expires<=int(time.time()) or not hmac.compare_digest(row.browser,digest(browser)):raise PermissionError("Invalid challenge")
    uid=row.user_id
    account=session.get(AccountState,uid)
    if account is None or not account.mfa_secret:raise PermissionError("MFA unavailable")
    if not accounts.check_mfa(session,uid,code,recovery_code):raise PermissionError("Invalid MFA")
    if session.execute(delete(SocialMFAChallenge).where(SocialMFAChallenge.digest==digest(raw),SocialMFAChallenge.expires>int(time.time()))).rowcount!=1:raise PermissionError("Challenge consumed")
    return uid
