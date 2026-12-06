"""WebAuthn ceremony service. Requires the optional maintained `webauthn` package.
The caller must require recent authentication for enrollment and rate-limit ceremonies.
"""
import secrets, time, hashlib
from sqlalchemy import String, Text, Integer, LargeBinary, ForeignKey, delete, update, select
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
    def _start(self,uid,purpose):
        raw=secrets.token_urlsafe(32); challenge=secrets.token_bytes(32)
        with self.db.transaction() as s: s.add(Ceremony(digest=self.digest(raw),user_id=uid,purpose=purpose,challenge=challenge,expires=int(time.time())+300))
        return raw,challenge
    def _consume(self,uid,purpose,raw):
        key=self.digest(raw)
        with self.db.transaction() as s:
            row=s.get(Ceremony,key)
            if not row or row.user_id!=uid or row.purpose!=purpose or row.expires<=time.time(): raise ValueError('Invalid or expired ceremony')
            if s.execute(delete(Ceremony).where(Ceremony.digest==key)).rowcount!=1: raise ValueError('Ceremony already used')
            return row.challenge
    def registration_options(self,uid,email):
        from webauthn.helpers.structs import AuthenticatorSelectionCriteria, UserVerificationRequirement, ResidentKeyRequirement
        raw,challenge=self._start(uid,'register')
        opts=self.backend.generate_registration_options(rp_id=self.rp_id,rp_name=self.rp_name,user_id=str(uid).encode(),user_name=email,challenge=challenge,authenticator_selection=AuthenticatorSelectionCriteria(resident_key=ResidentKeyRequirement.PREFERRED,user_verification=UserVerificationRequirement.REQUIRED))
        return raw,self.backend.options_to_json(opts)
    def register(self,uid,raw,credential):
        import base64
        challenge=self._consume(uid,'register',raw)
        from webauthn.helpers.exceptions import WebAuthnException
        try: verified=self.backend.verify_registration_response(credential=credential,expected_challenge=challenge,expected_rp_id=self.rp_id,expected_origin=self.origin,require_user_verification=True)
        except WebAuthnException: raise ValueError('Invalid credential') from None
        key=base64.urlsafe_b64encode(verified.credential_id).rstrip(b'=').decode()
        with self.db.transaction() as s: s.add(Passkey(id=key,user_id=uid,public_key=verified.credential_public_key,sign_count=verified.sign_count))
        return key
    def authentication_options(self,uid):
        from webauthn.helpers.structs import PublicKeyCredentialDescriptor, UserVerificationRequirement
        import base64
        with self.db.transaction() as s: rows=list(s.scalars(select(Passkey).where(Passkey.user_id==uid)))
        if not rows: raise ValueError('No passkeys registered')
        raw,challenge=self._start(uid,'login')
        opts=self.backend.generate_authentication_options(rp_id=self.rp_id,challenge=challenge,user_verification=UserVerificationRequirement.REQUIRED,allow_credentials=[PublicKeyCredentialDescriptor(id=base64.urlsafe_b64decode(r.id+'='*(-len(r.id)%4))) for r in rows])
        return raw,self.backend.options_to_json(opts)
    def authenticate(self,uid,raw,credential):
        challenge=self._consume(uid,'login',raw)
        with self.db.transaction() as s:
            row=s.get(Passkey,credential['id'],with_for_update=True)
            if not row or row.user_id!=uid: raise ValueError('Unknown credential')
            from webauthn.helpers.exceptions import WebAuthnException
            try: result=self.backend.verify_authentication_response(credential=credential,expected_challenge=challenge,expected_rp_id=self.rp_id,expected_origin=self.origin,credential_public_key=row.public_key,credential_current_sign_count=row.sign_count,require_user_verification=True)
            except WebAuthnException: raise ValueError('Invalid credential') from None
            old=row.sign_count
            if s.execute(update(Passkey).where(Passkey.id==row.id,Passkey.sign_count==old).values(sign_count=result.new_sign_count)).rowcount!=1: raise ValueError('Credential changed')
            return uid
