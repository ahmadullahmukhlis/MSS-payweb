"""Account recovery, email verification and TOTP MFA. Delivery is application-owned."""
import base64, hashlib, hmac, secrets, struct, time
from sqlalchemy import String, Integer, ForeignKey, delete, update, select
from sqlalchemy.orm import Mapped, mapped_column
from .database import Model
from .security import digest, BrowserSession
from .recovery import RecoveryCodes

def _mutation_count(session, statement):
    result = session.execute(statement)
    try:
        return result.rowcount
    finally:
        result.close()


def _execute_mutation(session, statement):
    result = session.execute(statement)
    result.close()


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
    def __init__(self,db,encryption=None,*,password_policy=None,password_blocklist=None):
        from .auth_password_input_policy import PasswordPolicy
        if password_policy is not None and not isinstance(password_policy,PasswordPolicy):
            raise TypeError("Expected password policy")
        import inspect
        if password_blocklist is not None and (not callable(password_blocklist) or inspect.iscoroutinefunction(password_blocklist)):
            raise TypeError("Expected synchronous password blocklist")
        self.db=db;self.encryption=encryption
        self.password_policy=PasswordPolicy(min_length=12,max_bytes=1024) if password_policy is None else password_policy
        self.password_blocklist=password_blocklist

    def validate_new_password(self,password):
        # The public credential endpoints accept at most 256 characters.
        if not isinstance(password,str) or not 12<=len(password)<=256:
            raise ValueError("Invalid password length")
        return self.password_policy.validate(password,blocklist=self.password_blocklist)
    def state(self,s,user_id):
        row=s.get(AccountState,user_id)
        if row is None: row=AccountState(user_id=user_id); s.add(row); s.flush()
        return row
    def issue(self,user_id,purpose,ttl=900):
        if purpose not in ('verify-email','reset-password','mfa-enroll'): raise ValueError('Invalid action')
        from .auth import User
        if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid account")
        if type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid action lifetime")
        with self.db.transaction() as s:
            result=s.execute(update(User).where(User.id==user_id).values(email=User.email))
            try:locked=result.rowcount
            finally:result.close()
            if locked!=1:raise ValueError("Unknown account")
            account=s.get(User,user_id)
            if account is None:raise ValueError("Unknown account")
            _,raw=self._issue_locked(s,account,purpose,ttl)
        return raw
    def _issue_locked(self,s,account,purpose,ttl):
        if type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid action lifetime")
        raw=secrets.token_urlsafe(32)
        s.add(AccountAction(digest=digest(raw),user_id=account.id,purpose=purpose,expires=int(time.time())+ttl))
        return account.email,raw

    def issue_reset_for_email(self,email,*,ttl=900):
        """Resolve the recipient and persist the action under the same account lock."""
        from .auth import User
        if not isinstance(email,str) or not 3<=len(email)<=254:raise ValueError("Invalid email")
        if type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid action lifetime")
        email=email.casefold()
        if len(email)>254:raise ValueError("Invalid email")
        with self.db.transaction() as s:
            result=s.execute(update(User).where(User.email==email).values(email=User.email))
            try:locked=result.rowcount
            finally:result.close()
            if locked!=1:return None
            account=s.scalar(select(User).where(User.email==email))
            if account is None:return None
            return self._issue_locked(s,account,"reset-password",ttl)

    def issue_verification_for_user(self,user_id,*,expected_email=None,ttl=900):
        from .auth import User
        if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid account")
        if type(ttl) is not int or not 1<=ttl<=86400:raise ValueError("Invalid action lifetime")
        if expected_email is not None:
            if not isinstance(expected_email,str) or not 3<=len(expected_email)<=254:
                raise ValueError("Invalid email")
            expected_email=expected_email.casefold()
            if len(expected_email)>254:raise ValueError("Invalid email")
        with self.db.transaction() as s:
            result=s.execute(update(User).where(User.id==user_id).values(email=User.email))
            try:locked=result.rowcount
            finally:result.close()
            if locked!=1:return None
            account=s.get(User,user_id)
            if account is None:return None
            if expected_email is not None and account.email!=expected_email:return None
            state=s.get(AccountState,user_id)
            if state and state.verified:return None
            return self._issue_locked(s,account,"verify-email",ttl)

    def consume(self,s,raw,purpose):
        from .auth import User
        import re
        if purpose not in ('verify-email','reset-password','mfa-enroll') or not isinstance(raw,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):
            raise ValueError("Invalid or expired action")
        key=digest(raw)
        owner=select(AccountAction.user_id).where(AccountAction.digest==key,AccountAction.purpose==purpose,
                                                    AccountAction.expires>int(time.time())).scalar_subquery()
        # Credential changes and action consumption follow the same owner-first lock order.
        result=s.execute(update(User).where(User.id==owner).values(email=User.email).execution_options(synchronize_session=False))
        try:locked=result.rowcount
        finally:result.close()
        if locked!=1:
            raise ValueError('Invalid or expired action')
        row=s.get(AccountAction,key,populate_existing=True)
        if not row or row.purpose!=purpose or row.expires<=time.time(): raise ValueError('Invalid or expired action')
        user_id=row.user_id
        result=s.execute(delete(AccountAction).where(AccountAction.digest==row.digest,AccountAction.purpose==purpose,AccountAction.expires>int(time.time())))
        try:removed=result.rowcount
        finally:result.close()
        if removed!=1:raise ValueError('Action already used')
        return user_id
    def verify_email(self,raw):
        with self.db.transaction() as s: self.state(s,self.consume(s,raw,'verify-email')).verified=1
    def reset_password(self,raw,password):
        from .auth import User,Token
        from argon2 import PasswordHasher
        self.validate_new_password(password)
        with self.db.transaction() as s:
            uid=self.consume(s,raw,'reset-password'); s.get(User,uid).password_hash=PasswordHasher().hash(password)
            for statement in (
                delete(AccountAction).where(AccountAction.user_id==uid,AccountAction.purpose.in_(('reset-password','mfa-enroll'))),
                delete(Token).where(Token.user_id==uid),
                delete(BrowserSession).where(BrowserSession.user_id==uid),
            ):
                result=s.execute(statement)
                result.close()
            from .account_token_revocation import revoke_personal_tokens
            revoke_personal_tokens(s,uid)
    @staticmethod
    def new_secret(): return base64.b32encode(secrets.token_bytes(20)).decode()
    @staticmethod
    def code(secret,step):
        import re
        if not isinstance(secret,str) or not re.fullmatch(r"[A-Z2-7]{32}",secret):
            raise ValueError("Invalid TOTP secret")
        if type(step) is not int or not 0<=step<2**64:
            raise ValueError("Invalid TOTP step")
        key=base64.b32decode(secret); data=hmac.new(key,struct.pack('>Q',step),hashlib.sha1).digest(); offset=data[-1]&15
        return str((struct.unpack('>I',data[offset:offset+4])[0]&0x7fffffff)%1000000).zfill(6)
    def matching_step(self,secret,code,now=None):
        if not isinstance(code,str) or len(code)!=6 or not code.isascii() or not code.isdigit(): return None
        import math
        timestamp=time.time() if now is None else now
        if type(timestamp) not in (int,float) or not 0<=timestamp<2**64 or not math.isfinite(timestamp):
            return None
        step=int(timestamp)//30
        for candidate in (step,step-1,step+1):
            if candidate>=0 and hmac.compare_digest(self.code(secret,candidate),code): return candidate
        return None
    def enable_mfa(self,user_id,secret,code,*,confirm_pending=None):
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid account")
        if confirm_pending is not None:
            from inspect import iscoroutinefunction,isasyncgenfunction,isgeneratorfunction
            if not callable(confirm_pending) or iscoroutinefunction(confirm_pending) or isasyncgenfunction(confirm_pending) or isgeneratorfunction(confirm_pending):
                raise TypeError("Expected synchronous enrollment confirmation")
        if not self.encryption: raise RuntimeError('Configure encryption first')
        step=self.matching_step(secret,code)
        if step is None: raise ValueError('Invalid TOTP')
        from .auth import Token,User
        with self.db.transaction() as s:
            if _mutation_count(s, update(User).where(User.id==user_id).values(email=User.email))!=1:
                raise ValueError('Unknown account')
            row=self.state(s,user_id)
            if row.mfa_secret: raise ValueError('MFA already enabled')
            if confirm_pending is not None:
                from .orm_tools import sync_call
                if sync_call(confirm_pending,s,user_id) is not True:raise ValueError('Invalid pending enrollment')
            if _mutation_count(s, update(AccountState).where(AccountState.user_id==user_id,AccountState.mfa_secret.is_(None)).values(mfa_secret=self.encryption.encrypt(secret.encode()),last_step=step))!=1: raise ValueError('MFA already enabled')
            codes=RecoveryCodes.replace(s,user_id)
            _execute_mutation(s, delete(Token).where(Token.user_id==user_id)); _execute_mutation(s, delete(BrowserSession).where(BrowserSession.user_id==user_id))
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
        from cryptography.fernet import InvalidToken
        try:
            step=self.matching_step(self.encryption.decrypt(row.mfa_secret).decode(),code)
        except (InvalidToken,ValueError,TypeError):
            return False
        if step is None: return False
        return _mutation_count(s, update(AccountState).where(AccountState.user_id==user_id,AccountState.last_step<step).values(last_step=step))==1

    def account_status(self,user_id):
        if type(user_id) is not int or not 1<=user_id<2**63: raise ValueError('Invalid account')
        with self.db.transaction() as s:
            row=s.get(AccountState,user_id)
            return {'verified':bool(row and row.verified),'mfa_enabled':bool(row and row.mfa_secret)}

    def email_verified(self,user_id):
        return self.account_status(user_id)['verified']

    def mfa_enabled(self,user_id):
        return self.account_status(user_id)['mfa_enabled']

    def issue_exclusive(self,user_id,purpose,*,ttl=900):
        from .auth import User
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid account")
        if purpose not in ("verify-email","reset-password","mfa-enroll") or type(ttl) is not int or not 1<=ttl<=86400:
            raise ValueError("Invalid account action")
        with self.db.transaction() as s:
            if _mutation_count(s, update(User).where(User.id==user_id).values(email=User.email))!=1:
                raise ValueError("Unknown account")
            _execute_mutation(s, delete(AccountAction).where(AccountAction.user_id==user_id,AccountAction.purpose==purpose))
            _,raw=self._issue_locked(s,s.get(User,user_id),purpose,ttl)
            return raw

    def action_counts(self,user_id):
        from sqlalchemy import select,func
        if type(user_id) is not int or not 1<=user_id<2**63: raise ValueError('Invalid account')
        with self.db.transaction() as s:
            rows=dict(s.execute(select(AccountAction.purpose,func.count()).where(AccountAction.user_id==user_id,AccountAction.expires>int(time.time())).group_by(AccountAction.purpose)).all())
        return {p:rows.get(p,0) for p in ('verify-email','reset-password','mfa-enroll')}

    def action_pending(self,user_id,purpose):
        if purpose not in ('verify-email','reset-password','mfa-enroll'): raise ValueError('Invalid action')
        return self.action_counts(user_id)[purpose]>0

    def revoke_actions(self,user_id,purpose=None):
        if type(user_id) is not int or not 1<=user_id<2**63 or purpose is not None and purpose not in ('verify-email','reset-password','mfa-enroll'): raise ValueError('Invalid action selection')
        stmt=delete(AccountAction).where(AccountAction.user_id==user_id)
        if purpose is not None: stmt=stmt.where(AccountAction.purpose==purpose)
        from .auth import User
        with self.db.transaction() as s:
            if _mutation_count(s, update(User).where(User.id==user_id).values(email=User.email))!=1:return 0
            return _mutation_count(s, stmt)

    def revoke_action_token(self,user_id,purpose,raw):
        """Revoke only the selected token, without exposing its digest."""
        from .auth import User
        import re
        if type(user_id) is not int or not 1<=user_id<2**63 or purpose not in ('verify-email','reset-password','mfa-enroll') or not isinstance(raw,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):
            raise ValueError("Invalid action selection")
        with self.db.transaction() as s:
            if _mutation_count(s, update(User).where(User.id==user_id).values(email=User.email))!=1:return False
            return _mutation_count(s, delete(AccountAction).where(AccountAction.user_id==user_id,AccountAction.purpose==purpose,AccountAction.digest==digest(raw)))==1

    def action_token_status(self,user_id,purpose,raw):
        import re
        if type(user_id) is not int or not 1<=user_id<2**63 or purpose not in ("verify-email","reset-password","mfa-enroll") or not isinstance(raw,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):
            raise ValueError("Invalid action selection")
        with self.db.transaction() as s:
            expires=s.scalar(select(AccountAction.expires).where(AccountAction.user_id==user_id,AccountAction.purpose==purpose,AccountAction.digest==digest(raw)))
            if expires is None:return None
            remaining=max(0,expires-int(time.time()))
            return {"purpose":purpose,"active":remaining>0,"expires":expires,"remaining":remaining}

    def action_expirations(self,user_id,purpose,*,limit=100):
        from sqlalchemy import select
        if type(user_id) is not int or not 1<=user_id<2**63 or purpose not in ('verify-email','reset-password','mfa-enroll') or type(limit) is not int or not 1<=limit<=100: raise ValueError('Invalid action selection')
        with self.db.transaction() as s:
            return tuple(s.scalars(select(AccountAction.expires).where(AccountAction.user_id==user_id,AccountAction.purpose==purpose,AccountAction.expires>int(time.time())).order_by(AccountAction.expires).limit(limit)))

    def prune_expired_actions(self,*,limit=500):
        from sqlalchemy import select
        if type(limit) is not int or not 1<=limit<=500: raise ValueError('Invalid limit')
        now=int(time.time())
        with self.db.transaction() as s:
            ids=select(AccountAction.digest).where(AccountAction.expires<=now).order_by(AccountAction.digest).limit(limit)
            return _mutation_count(s, delete(AccountAction).where(AccountAction.digest.in_(ids),AccountAction.expires<=now))

    def prune_account_actions(self,user_id):
        if type(user_id) is not int or not 1<=user_id<2**63: raise ValueError('Invalid account')
        from .auth import User
        with self.db.transaction() as s:
            if _mutation_count(s, update(User).where(User.id==user_id).values(email=User.email))!=1:return 0
            return _mutation_count(s, delete(AccountAction).where(AccountAction.user_id==user_id,AccountAction.expires<=int(time.time())))

    def action_lifecycle(self,user_id):
        """Report active and expired actions from one account-scoped query."""
        from sqlalchemy import func,case
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid account")
        now=int(time.time())
        result={p:{"active":0,"expired":0,"next_expiry":None} for p in ("verify-email","reset-password","mfa-enroll")}
        with self.db.transaction() as s:
            active=case((AccountAction.expires>now,1),else_=0)
            expiry=case((AccountAction.expires>now,AccountAction.expires),else_=None)
            rows=s.execute(select(AccountAction.purpose,func.count(),func.sum(active),func.min(expiry)).where(AccountAction.user_id==user_id,AccountAction.purpose.in_(tuple(result))).group_by(AccountAction.purpose))
            for purpose,total,count,next_expiry in rows:
                result[purpose]={"active":count,"expired":total-count,"next_expiry":next_expiry}
        return result

    def prune_account_action_batch(self,user_id,*,purpose=None,limit=100):
        from .auth import User
        if type(user_id) is not int or not 1<=user_id<2**63:raise ValueError("Invalid account")
        if purpose is not None and purpose not in ("verify-email","reset-password","mfa-enroll"):raise ValueError("Invalid purpose")
        if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid limit")
        now=int(time.time())
        conditions=[AccountAction.user_id==user_id,AccountAction.expires<=now]
        if purpose is not None:conditions.append(AccountAction.purpose==purpose)
        with self.db.transaction() as s:
            if _mutation_count(s, update(User).where(User.id==user_id).values(email=User.email))!=1:return 0
            ids=select(AccountAction.digest).where(*conditions).order_by(AccountAction.expires,AccountAction.digest).limit(limit)
            return _mutation_count(s, delete(AccountAction).where(*conditions,AccountAction.digest.in_(ids)))

    def recovery_inventory(self,user_id):
        if type(user_id) is not int or not 1<=user_id<2**63:
            raise ValueError("Invalid account")
        with self.db.transaction() as s:
            row=s.get(AccountState,user_id)
            enabled=bool(row and row.mfa_secret)
            return {"enabled":enabled,"remaining":RecoveryCodes.count(s,user_id) if enabled else 0}

    def account_security_report(self,user_id):
        return {**self.account_status(user_id),'pending_actions':self.action_counts(user_id)}
