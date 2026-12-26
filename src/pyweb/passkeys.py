"""WebAuthn ceremony service. Requires the optional maintained `webauthn` package.
The caller must require recent authentication for enrollment and rate-limit ceremonies.
"""
import secrets, time, hashlib, re, hmac
from sqlalchemy import String, Text, Integer, LargeBinary, ForeignKey, delete, update, select, func
from sqlalchemy.orm import Mapped,mapped_column
from sqlalchemy.dialects.mysql import VARCHAR
from .database import Model

class Passkey(Model):
    __tablename__='pyweb_passkeys'
    id:Mapped[str]=mapped_column(String(1024).with_variant(VARCHAR(1024,charset='ascii',collation='ascii_bin'),'mysql'),primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'),index=True)
    public_key:Mapped[bytes]=mapped_column(LargeBinary)
    sign_count:Mapped[int]=mapped_column(Integer)
class Ceremony(Model):
    __tablename__='pyweb_passkey_ceremonies'
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'))
    purpose:Mapped[str]=mapped_column(String(20))
    challenge:Mapped[bytes]=mapped_column(LargeBinary)
    expires:Mapped[int]=mapped_column(Integer,index=True)

class Passkeys:
    def __init__(self,db,rp_id,origin,rp_name='PyWeb',backend=None):
        from urllib.parse import urlsplit
        url=urlsplit(origin)
        if not url.hostname or url.username or url.password or url.path or url.query or url.fragment or not (url.scheme=='https' or (url.scheme=='http' and url.hostname=='localhost')) or not (url.hostname==rp_id or url.hostname.endswith('.'+rp_id)):
            raise ValueError('Valid secure origin and RP ID required')
        if backend is None:
            import webauthn as backend
        self.db,self.rp_id,self.origin,self.rp_name,self.backend=db,rp_id,origin,rp_name,backend
    @staticmethod
    def digest(token): return hashlib.sha256(token.encode()).hexdigest()
    @staticmethod
    def _identity(uid):
        if type(uid) is not int or not 1<=uid<2**63:raise ValueError("Invalid user identity")
        return uid
    @staticmethod
    def _purpose(purpose):
        if purpose not in ("register","login"):raise ValueError("Invalid ceremony purpose")
        return purpose
    @staticmethod
    def _account_version(session,uid,*,lock=False):
        from .auth import User
        from .accounts import AccountState
        if lock and session.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:
            raise ValueError("Unknown account")
        user=session.get(User,uid)
        if user is None:raise ValueError("Unknown account")
        state=session.get(AccountState,uid)
        # Length-prefixed account security fields avoid ambiguous concatenation.
        import json
        value=json.dumps([user.email,user.password_hash,state.mfa_secret if state else None],ensure_ascii=True,separators=(",",":"))
        return hashlib.sha256(value.encode()).digest()

    def _start(self,uid,purpose,*,version=None):
        from .auth import User
        self._identity(uid);self._purpose(purpose)
        raw=secrets.token_urlsafe(32); challenge=secrets.token_bytes(32)
        with self.db.transaction() as s:
            if s.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:
                raise ValueError("Unknown account")
            now=int(time.time())
            s.execute(delete(Ceremony).where(Ceremony.user_id==uid,Ceremony.expires<=now))
            scope=(Ceremony.user_id==uid,Ceremony.purpose==purpose)
            if s.scalar(select(func.count()).select_from(Ceremony).where(*scope))>=10:
                raise ValueError("Too many pending ceremonies")
            if version is not None:
                if not isinstance(version,bytes) or len(version)!=32 or not hmac.compare_digest(self._account_version(s,uid),version):
                    raise ValueError("Account security changed")
                # Keep the version server-side; return only the random challenge.
                stored=challenge+version
            else:stored=challenge
            s.add(Ceremony(digest=self.digest(raw),user_id=uid,purpose=purpose,challenge=stored,expires=now+300))
        return raw,challenge
    def discard_ceremony(self,uid,purpose,raw):
        self._identity(uid);self._purpose(purpose)
        if not isinstance(raw,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):raise ValueError("Invalid ceremony")
        with self.db.transaction() as s:
            return bool(s.execute(delete(Ceremony).where(Ceremony.digest==self.digest(raw),Ceremony.user_id==uid,Ceremony.purpose==purpose)).rowcount)

    def _options_json(self,uid,purpose,raw,build):
        # Compensate only the exact new ceremony if the options provider fails.
        try:
            options=self.backend.options_to_json(build())
            import json
            if not isinstance(options,str) or len(options.encode("utf-8"))>65536 or not isinstance(json.loads(options),dict):
                raise ValueError("Invalid authenticator options")
            return raw,options
        except Exception:
            self.discard_ceremony(uid,purpose,raw)
            raise

    def _consume(self,uid,purpose,raw,*,bound=False):
        self._identity(uid);self._purpose(purpose)
        if not isinstance(raw,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):raise ValueError("Invalid ceremony")
        key=self.digest(raw)
        with self.db.transaction() as s:
            row=s.get(Ceremony,key)
            if not row or row.user_id!=uid or row.purpose!=purpose or row.expires<=time.time(): raise ValueError('Invalid or expired ceremony')
            if s.execute(delete(Ceremony).where(Ceremony.digest==key,Ceremony.user_id==uid,Ceremony.purpose==purpose,Ceremony.expires>int(time.time()))).rowcount!=1: raise ValueError('Ceremony already used')
            stored=row.challenge
            if bound:
                if len(stored)!=64 or not hmac.compare_digest(stored[32:],self._account_version(s,uid)):
                    raise ValueError("Account security changed")
                return stored[:32],stored[32:]
            if len(stored)!=32:raise ValueError("Bound ceremony requires security verification")
            return stored
    def registration_options(self,uid,email,*,version=None):
        from webauthn.helpers.structs import AuthenticatorSelectionCriteria, UserVerificationRequirement, ResidentKeyRequirement
        raw,challenge=self._start(uid,'register',version=version)
        return self._options_json(uid,'register',raw,lambda:self.backend.generate_registration_options(rp_id=self.rp_id,rp_name=self.rp_name,user_id=str(uid).encode(),user_name=email,challenge=challenge,authenticator_selection=AuthenticatorSelectionCriteria(resident_key=ResidentKeyRequirement.PREFERRED,user_verification=UserVerificationRequirement.REQUIRED)))
    def register(self,uid,raw,credential,*,bound=False):
        import base64
        consumed=self._consume(uid,'register',raw,bound=bound)
        challenge,version=consumed if bound else (consumed,None)
        from webauthn.helpers.exceptions import WebAuthnException
        try: verified=self.backend.verify_registration_response(credential=credential,expected_challenge=challenge,expected_rp_id=self.rp_id,expected_origin=self.origin,require_user_verification=True)
        except WebAuthnException: raise ValueError('Invalid credential') from None
        key=base64.urlsafe_b64encode(verified.credential_id).rstrip(b'=').decode()
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,1024}",key) or type(verified.sign_count) is not int or not 0<=verified.sign_count<2**31:
            raise ValueError("Invalid verified credential")
        with self.db.transaction() as s:
            if bound and not hmac.compare_digest(self._account_version(s,uid,lock=True),version):
                raise ValueError("Account security changed")
            from sqlalchemy import func
            if s.scalar(select(func.count()).select_from(Passkey).where(Passkey.user_id==uid))>=100:
                raise ValueError("Passkey inventory limit")
            s.add(Passkey(id=key,user_id=uid,public_key=verified.credential_public_key,sign_count=verified.sign_count))
        return key
    def authentication_options(self,uid,*,version=None):
        from webauthn.helpers.structs import PublicKeyCredentialDescriptor, UserVerificationRequirement
        import base64
        self._identity(uid)
        with self.db.transaction() as s: rows=list(s.scalars(select(Passkey).where(Passkey.user_id==uid).order_by(Passkey.id).limit(101)))
        if not rows or len(rows)>100: raise ValueError('Passkey inventory unavailable')
        raw,challenge=self._start(uid,'login',version=version)
        return self._options_json(uid,'login',raw,lambda:self.backend.generate_authentication_options(rp_id=self.rp_id,challenge=challenge,user_verification=UserVerificationRequirement.REQUIRED,allow_credentials=[PublicKeyCredentialDescriptor(id=base64.urlsafe_b64decode(r.id+'='*(-len(r.id)%4))) for r in rows]))
    def authenticate(self,uid,raw,credential,*,bound=False,on_verified=None):
        if on_verified is not None and not callable(on_verified):raise TypeError('Invalid session callback')
        if not isinstance(credential,dict) or not isinstance(credential.get("id"),str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,1024}",credential["id"]):
            raise ValueError("Invalid credential identity")
        consumed=self._consume(uid,'login',raw,bound=bound)
        challenge,version=consumed if bound else (consumed,None)
        with self.db.transaction() as s:
            if bound and not hmac.compare_digest(self._account_version(s,uid,lock=True),version):
                raise ValueError("Account security changed")
            row=s.get(Passkey,credential['id'],with_for_update=True)
            if not row or row.user_id!=uid: raise ValueError('Unknown credential')
            from webauthn.helpers.exceptions import WebAuthnException
            try: result=self.backend.verify_authentication_response(credential=credential,expected_challenge=challenge,expected_rp_id=self.rp_id,expected_origin=self.origin,credential_public_key=row.public_key,credential_current_sign_count=row.sign_count,require_user_verification=True)
            except WebAuthnException: raise ValueError('Invalid credential') from None
            old=row.sign_count
            counter=result.new_sign_count
            if type(counter) is not int or not 0<=counter<2**31 or (old!=0 and counter<=old):
                raise ValueError("Invalid credential counter")
            if s.execute(update(Passkey).where(Passkey.id==row.id,Passkey.user_id==uid,Passkey.sign_count==old).values(sign_count=counter)).rowcount!=1: raise ValueError('Credential changed')
            if on_verified is None:return uid
            from .orm_tools import sync_call
            return sync_call(on_verified,s,uid)

    def inventory(self,uid,*,after="",limit=20):
        self._identity(uid)
        if not isinstance(after,str) or not re.fullmatch(r"[A-Za-z0-9_-]{0,1024}",after) or type(limit) is not int or not 1<=limit<=100:
            raise ValueError("Invalid passkey page")
        with self.db.transaction() as s:
            rows=list(s.scalars(select(Passkey.id).where(Passkey.user_id==uid,Passkey.id>after).order_by(Passkey.id).limit(limit+1)))
        return {"data":[{"id":key} for key in rows[:limit]],"next_after":rows[limit-1] if len(rows)>limit else None}

    def count(self,uid):
        from sqlalchemy import func
        self._identity(uid)
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(Passkey).where(Passkey.user_id==uid))

    def cancel_ceremonies(self,uid,purpose):
        self._identity(uid);self._purpose(purpose)
        from .auth import User
        with self.db.transaction() as s:
            if s.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:return 0
            return s.execute(delete(Ceremony).where(Ceremony.user_id==uid,Ceremony.purpose==purpose)).rowcount

    def prune_ceremonies(self,*,limit=500):
        if type(limit) is not int or not 1<=limit<=500:raise ValueError("Invalid cleanup limit")
        now=int(time.time())
        with self.db.transaction() as s:
            keys=list(s.scalars(select(Ceremony.digest).where(Ceremony.expires<=now).order_by(Ceremony.digest).limit(limit+1)))
            removed=s.execute(delete(Ceremony).where(Ceremony.digest.in_(keys[:limit]),Ceremony.expires<=now)).rowcount if keys else 0
        return {"removed":removed,"more":len(keys)>limit}
