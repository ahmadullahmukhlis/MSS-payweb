"""Account recovery, email verification and TOTP MFA. Delivery is application-owned."""
import base64, hashlib, hmac, secrets, struct, time
from sqlalchemy import String, Integer, ForeignKey, delete, update
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .security import digest, BrowserSession
from .recovery import RecoveryCodes

class AccountState(Model):
    __tablename__='account_states'
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),primary_key=True)
    verified:Mapped[int]=mapped_column(Integer,default=0)
    mfa_secret:Mapped[str|None]=mapped_column(String(512),nullable=True)
    last_step:Mapped[int]=mapped_column(Integer,default=-1)

class AccountAction(Model):
    __tablename__='account_actions'
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
    purpose:Mapped[str]=mapped_column(String(30))
    expires:Mapped[int]=mapped_column(Integer)

class Accounts:
    def __init__(self,db,encryption=None): self.db=db; self.encryption=encryption
    def state(self,s,user_id):
        row=s.get(AccountState,user_id)
        if row is None: row=AccountState(user_id=user_id); s.add(row); s.flush()
        return row
    def issue(self,user_id,purpose,ttl=900):
        if purpose not in ('verify-email','reset-password','mfa-enroll'): raise ValueError('Invalid action')
        raw=secrets.token_urlsafe(32)
        with self.db.transaction() as s: s.add(AccountAction(digest=digest(raw),user_id=user_id,purpose=purpose,expires=int(time.time())+ttl))
        return raw
    def consume(self,s,raw,purpose):
        row=s.get(AccountAction,digest(raw))
        if not row or row.purpose!=purpose or row.expires<=time.time(): raise ValueError('Invalid or expired action')
        user_id=row.user_id
        if s.execute(delete(AccountAction).where(AccountAction.digest==row.digest,AccountAction.purpose==purpose,AccountAction.expires>int(time.time()))).rowcount!=1: raise ValueError('Action already used')
        return user_id
    def verify_email(self,raw):
        with self.db.transaction() as s: self.state(s,self.consume(s,raw,'verify-email')).verified=1
    def reset_password(self,raw,password):
        from .auth import User,Token
        from argon2 import PasswordHasher
        if not 12<=len(password)<=256: raise ValueError('Password must be 12–256 characters')
        with self.db.transaction() as s:
            uid=self.consume(s,raw,'reset-password'); s.get(User,uid).password_hash=PasswordHasher().hash(password)
            s.execute(delete(AccountAction).where(AccountAction.user_id==uid,AccountAction.purpose=='reset-password'))
            s.execute(delete(Token).where(Token.user_id==uid)); s.execute(delete(BrowserSession).where(BrowserSession.user_id==uid))
            from .account_token_revocation import revoke_personal_tokens
            revoke_personal_tokens(s,uid)
    @staticmethod
    def new_secret(): return base64.b32encode(secrets.token_bytes(20)).decode()
    @staticmethod
    def code(secret,step):
        key=base64.b32decode(secret); data=hmac.new(key,struct.pack('>Q',step),hashlib.sha1).digest(); offset=data[-1]&15
        return str((struct.unpack('>I',data[offset:offset+4])[0]&0x7fffffff)%1000000).zfill(6)
    def matching_step(self,secret,code,now=None):
        if not isinstance(code,str) or len(code)!=6 or not code.isascii() or not code.isdigit(): return None
        step=int(time.time() if now is None else now)//30
        for candidate in (step,step-1,step+1):
            if candidate>=0 and hmac.compare_digest(self.code(secret,candidate),code): return candidate
        return None
    def enable_mfa(self,user_id,secret,code):
        if not self.encryption: raise RuntimeError('Configure encryption first')
        step=self.matching_step(secret,code)
        if step is None: raise ValueError('Invalid TOTP')
        from .auth import Token
        with self.db.transaction() as s:
            row=self.state(s,user_id)
            if row.mfa_secret: raise ValueError('MFA already enabled')
            if s.execute(update(AccountState).where(AccountState.user_id==user_id,AccountState.mfa_secret.is_(None)).values(mfa_secret=self.encryption.encrypt(secret.encode()),last_step=step)).rowcount!=1: raise ValueError('MFA already enabled')
            codes=RecoveryCodes.replace(s,user_id)
            s.execute(delete(Token).where(Token.user_id==user_id)); s.execute(delete(BrowserSession).where(BrowserSession.user_id==user_id))
            from .account_token_revocation import revoke_personal_tokens
            revoke_personal_tokens(s,user_id)
            return codes
    def check_mfa(self,s,user_id,code,recovery_code=None):
        row=s.get(AccountState,user_id)
        if not row or not row.mfa_secret: return True
        if recovery_code is not None:
            if code is not None: return False
            return RecoveryCodes.consume(s,user_id,recovery_code)
        if not self.encryption: return False
        step=self.matching_step(self.encryption.decrypt(row.mfa_secret).decode(),code)
        if step is None: return False
        return s.execute(update(AccountState).where(AccountState.user_id==user_id,AccountState.last_step<step).values(last_step=step)).rowcount==1
