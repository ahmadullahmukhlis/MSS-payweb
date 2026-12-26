import hashlib,secrets,time,json
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from sqlalchemy import String,Integer,ForeignKey,select,delete
from sqlalchemy.orm import Mapped,mapped_column
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from .database import Model
from .security import Sessions
from .accounts import Accounts, AccountState
from .recovery import RecoveryCodes
from .security import BrowserSession
from fastapi import Response
from .services import RateLimiter
from starlette.requests import Request
from sqlalchemy.exc import IntegrityError

class User(Model):
    __tablename__='users'
    id:Mapped[int]=mapped_column(primary_key=True)
    email:Mapped[str]=mapped_column(String(254),unique=True)
    password_hash:Mapped[str]=mapped_column(String(512))
class Token(Model):
    __tablename__='auth_tokens'
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    user_id:Mapped[int]=mapped_column(ForeignKey('users.id',ondelete='CASCADE'))
    expires:Mapped[int]=mapped_column(Integer)
class Credentials(BaseModel):
    email:str=Field(min_length=3,max_length=254,pattern=r'^[^\s@]+@[^\s@]+\.[^\s@]+$')
    password:str=Field(min_length=12,max_length=256)
    otp:str|None=Field(default=None,max_length=6)
    recovery_code:str|None=Field(default=None,max_length=32)

class SessionCredentials(Credentials):
    remember:bool=Field(default=False,strict=True)

class RecoveryRotation(BaseModel):
    password:str=Field(min_length=12,max_length=256)
    otp:str=Field(min_length=6,max_length=6)
class EnrollmentStart(BaseModel):
    password:str=Field(min_length=12,max_length=256)

class EnrollmentFinish(RecoveryRotation):
    enrollment_token:str=Field(max_length=2048)

class Auth:
    def __init__(self,db,*,secure_cookies=True,encryption=None,spa_sessions=False):
        if type(spa_sessions) is not bool:raise ValueError('Invalid SPA session setting')
        self.db=db; self.hasher=PasswordHasher(); self.bearer=HTTPBearer(auto_error=False); self.router=APIRouter(prefix='/auth',tags=['auth']); self.dummy=self.hasher.hash(secrets.token_hex(32)); self.limiter=RateLimiter(10,60)
        self.sessions=Sessions(db,secure=secure_cookies); self.accounts=Accounts(db,encryption)
        def limited(request:Request):
            if not self.limiter.allow(request.client.host if request.client else 'unknown'): raise HTTPException(429,'Too many attempts')
        def issue(session,user):
            raw=secrets.token_urlsafe(32); session.add(Token(digest=self.digest(raw),user_id=user.id,expires=int(time.time())+86400)); return {'access_token':raw,'token_type':'bearer','expires_in':86400}
        @self.router.post('/register',status_code=201,dependencies=[Depends(limited)])
        def register(data:Credentials):
            try:
                with db.transaction() as session:
                    user=User.create(session,email=data.email.casefold(),password_hash=self.hasher.hash(data.password)); return issue(session,user)
            except IntegrityError: raise HTTPException(409,'Account already exists')
        def authenticate(session,data):
            user=User.query(session).where('email',data.email.casefold()).first()
            try: valid=self.hasher.verify(user.password_hash if user else self.dummy,data.password)
            except (VerificationError,InvalidHashError): valid=False
            if not user or not valid: raise HTTPException(401,'Invalid credentials or verification code')
            if not self.accounts.check_mfa(session,user.id,data.otp,data.recovery_code):
                raise HTTPException(401,{'code':'mfa_required','message':'Verification required or invalid verification code'})
            if self.hasher.check_needs_rehash(user.password_hash): user.password_hash=self.hasher.hash(data.password)
            return user
        @self.router.post('/login',dependencies=[Depends(limited)])
        def login(data:Credentials):
            with db.transaction() as session: return issue(session,authenticate(session,data))
        @self.router.post('/session/login',dependencies=[Depends(limited)])
        def session_login(data:SessionCredentials,request:Request,response:Response):
            if not request.headers.get('content-type','').lower().startswith('application/json'): raise HTTPException(415,'JSON required')
            with db.transaction() as session:
                user=authenticate(session,data)
                return {'csrf_token':self.sessions.create(session,user.id,response,request.cookies.get(self.sessions.cookie),remember=data.remember)}
        @self.router.post('/session/register',status_code=201,dependencies=[Depends(limited)])
        def session_register(data:SessionCredentials,request:Request,response:Response):
            if not spa_sessions:raise HTTPException(404,'SPA authentication disabled')
            if not request.headers.get('content-type','').lower().startswith('application/json'):raise HTTPException(415,'JSON required')
            try:
                with db.transaction() as session:
                    user=User.create(session,email=data.email.casefold(),password_hash=self.hasher.hash(data.password))
                    return {'csrf_token':self.sessions.create(session,user.id,response,request.cookies.get(self.sessions.cookie),remember=data.remember)}
            except IntegrityError:raise HTTPException(409,'Account already exists')
        @self.router.get('/session/csrf')
        def session_csrf(request:Request,response:Response,uid=Depends(self.sessions.current)):
            if not spa_sessions:raise HTTPException(404,'SPA authentication disabled')
            response.headers['Cache-Control']='no-store'
            return {'csrf_token':self.sessions.csrf_token(request,uid)}
        @self.router.get('/session/me')
        def session_me(uid=Depends(self.sessions.current)):
            with db.transaction() as session:
                user=session.get(User,uid)
                if not user: raise HTTPException(401,'Invalid session')
                return {'id':user.id,'email':user.email}
        @self.router.post('/session/logout',status_code=204)
        def session_logout(request:Request,response:Response,uid=Depends(self.sessions.current)):
            self.sessions.revoke(request,response)

        def current(request:Request,credentials:HTTPAuthorizationCredentials|None=Depends(self.bearer)):
            if spa_sessions and not request.headers.getlist('authorization') and self.sessions.cookie in request.cookies:
                uid=self.sessions.current(request)
                with db.transaction() as session:
                    user=session.get(User,uid)
                    if not user:raise HTTPException(401,'Invalid session')
                    return {'id':user.id,'email':user.email}
            if credentials is None: raise HTTPException(401,'Authentication required',headers={'WWW-Authenticate':'Bearer'})
            with db.transaction() as session:
                token=session.get(Token,self.digest(credentials.credentials))
                if not token or token.expires<=time.time(): raise HTTPException(401,'Invalid or expired token')
                user=session.get(User,token.user_id)
                if not user: raise HTTPException(401,'Invalid token')
                return {'id':user.id,'email':user.email}
        self.current_user=current
        from .auth_guards import default_guards
        self.guards=default_guards(self)
        def password_ok(account,password):
            try: return self.hasher.verify(account.password_hash,password)
            except (VerificationError,InvalidHashError): return False
        @self.router.post('/mfa/enroll/start',dependencies=[Depends(limited)])
        def enroll_start(data:EnrollmentStart,response:Response,user=Depends(current)):
            if not self.accounts.encryption: raise HTTPException(503,'MFA encryption not configured')
            with db.transaction() as s:
                account=s.get(User,user['id']); row=s.get(AccountState,user['id'])
                if not password_ok(account,data.password): raise HTTPException(401,'Invalid credentials')
                if row and row.mfa_secret: raise HTTPException(409,'MFA already enabled')
                secret=self.accounts.new_secret()
                token=self.accounts.encryption.encrypt(json.dumps({'purpose':'mfa-enrollment','uid':user['id'],'secret':secret}).encode())
                from urllib.parse import quote,urlencode
                uri='otpauth://totp/'+quote('PyWeb:'+account.email,safe='')+'?'+urlencode({'secret':secret,'issuer':'PyWeb','digits':6,'period':30})
                response.headers['Cache-Control']='no-store'
                return {'secret':secret,'otpauth_uri':uri,'enrollment_token':token,'expires_in':300}
        @self.router.post('/mfa/enroll/confirm',dependencies=[Depends(limited)])
        def enroll_finish(data:EnrollmentFinish,response:Response,user=Depends(current)):
            if not self.accounts.encryption: raise HTTPException(503,'MFA encryption not configured')
            from cryptography.fernet import InvalidToken
            try:
                payload=json.loads(self.accounts.encryption.decrypt(data.enrollment_token,ttl=300))
                if payload['purpose']!='mfa-enrollment' or payload['uid']!=user['id']: raise ValueError('Invalid enrollment')
                with db.transaction() as s:
                    if not password_ok(s.get(User,user['id']),data.password): raise HTTPException(401,'Invalid credentials')
                codes=self.accounts.enable_mfa(user['id'],payload['secret'],data.otp)
            except (InvalidToken,ValueError,KeyError,TypeError,IntegrityError): raise HTTPException(400,'Invalid enrollment or verification code') from None
            response.headers['Cache-Control']='no-store'
            return {'recovery_codes':codes,'reauthenticate':True}
        @self.router.get('/mfa/recovery/status')
        def recovery_status(user=Depends(current)):
            with db.transaction() as session:
                return {'remaining':RecoveryCodes.count(session,user['id'])}
        @self.router.post('/mfa/recovery/rotate',dependencies=[Depends(limited)])
        def rotate_recovery(data:RecoveryRotation,response:Response,user=Depends(current)):
            with db.transaction() as session:
                uid=user['id']; row=session.get(AccountState,uid); account=session.get(User,uid)
                try: valid=self.hasher.verify(account.password_hash,data.password)
                except (VerificationError,InvalidHashError): valid=False
                if not valid or not row or not row.mfa_secret or not self.accounts.check_mfa(session,uid,data.otp):
                    raise HTTPException(401,'Invalid credentials or verification code')
                codes=RecoveryCodes.replace(session,uid)
                session.execute(delete(Token).where(Token.user_id==uid))
                session.execute(delete(BrowserSession).where(BrowserSession.user_id==uid))
                response.headers['Cache-Control']='no-store'
                return {'recovery_codes':codes, 'reauthenticate':True}
        @self.router.get('/me')
        def me(user=Depends(current)): return user
        @self.router.post('/logout',status_code=204)
        def logout(request:Request,response:Response,credentials:HTTPAuthorizationCredentials|None=Depends(self.bearer),user=Depends(current)):
            if credentials is None:
                self.sessions.revoke(request,response)
                return
            with db.transaction() as session: session.execute(delete(Token).where(Token.digest==self.digest(credentials.credentials)))
    @staticmethod
    def digest(value): return hashlib.sha256(value.encode()).hexdigest()
