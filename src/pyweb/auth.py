import hashlib,secrets,time,json,re
from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, InvalidHashError
from sqlalchemy import String,Integer,ForeignKey,select,delete,update
from sqlalchemy.orm import Mapped,mapped_column
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field, field_validator
from .database import Model
from .security import Sessions
from .accounts import Accounts, AccountState, AccountAction, _mutation_count, _execute_mutation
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

    @field_validator("email")
    @classmethod
    def validate_normalized_email(cls,value):
        if len(value.casefold())>254:
            raise ValueError("Normalized email exceeds maximum length")
        return value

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
    def __init__(self,db,*,secure_cookies=True,encryption=None,spa_sessions=False,password_policy=None,password_blocklist=None):
        if type(spa_sessions) is not bool:raise ValueError('Invalid SPA session setting')
        from .fortify import AccountRoute
        self.spa_sessions=spa_sessions
        self.db=db; self.hasher=PasswordHasher(); self.bearer=HTTPBearer(auto_error=False)
        class AuthRoute(AccountRoute):
            def get_route_handler(self):
                handler=super().get_route_handler()
                async def handle(request):
                    response=await handler(request)
                    response.headers["Cache-Control"]="no-store"
                    return response
                return handle
        self.router=APIRouter(prefix='/auth',tags=['auth'],route_class=AuthRoute)
        self.dummy=self.hasher.hash(secrets.token_hex(32)); self.limiter=RateLimiter(10,60)
        self.account_limiter=RateLimiter(10,60)
        self.sessions=Sessions(db,secure=secure_cookies); self.accounts=Accounts(db,encryption,password_policy=password_policy,password_blocklist=password_blocklist)
        def admit(limiter,key):
            if limiter.allow(key) is True:return
            headers={}
            retry=getattr(limiter,"retry_after",None)
            if callable(retry):
                seconds=retry(key)
                if type(seconds) is int and seconds>0:headers["Retry-After"]=str(seconds)
            raise HTTPException(429,"Too many attempts",headers=headers)
        def limited(request:Request):
            admit(self.limiter,request.client.host if request.client else 'unknown')
        def account_limit(action,identity):
            admit(self.account_limiter,action+":"+hashlib.sha256(str(identity).encode()).hexdigest())
        def require_json(request):
            values=request.headers.getlist("content-type")
            if len(values)!=1 or values[0].split(";",1)[0].strip().lower()!="application/json":
                raise HTTPException(415,"JSON required")
        def issue(session,user):
            raw=secrets.token_urlsafe(32); session.add(Token(digest=self.digest(raw),user_id=user.id,expires=int(time.time())+86400)); return {'access_token':raw,'token_type':'bearer','expires_in':86400}
        def validate_new_password(password):
            try:self.accounts.validate_new_password(password)
            except ValueError:raise HTTPException(422,"Password does not meet requirements") from None
        @self.router.get('/password/requirements')
        def password_requirements():
            policy=self.accounts.password_policy
            return {"minimum_characters":max(12,policy.min_length),
                    "maximum_characters":256,"maximum_utf8_bytes":policy.max_bytes}
        @self.router.post('/register',status_code=201,dependencies=[Depends(limited)])
        def register(data:Credentials,request:Request):
            require_json(request)
            if request.headers.getlist('authorization'):raise HTTPException(400,'Anonymous registration required')
            account_limit('register',data.email.casefold())
            validate_new_password(data.password)
            try:
                with db.transaction() as session:
                    user=User.create(session,email=data.email.casefold(),password_hash=self.hasher.hash(data.password)); return issue(session,user)
            except IntegrityError: raise HTTPException(409,'Account already exists')
        def authenticate(session,data):
            # Credential issuance and security-state changes use the same
            # account row lock. SQLite requires a write before reading.
            email=data.email.casefold()
            result=session.execute(update(User).where(User.email==email).values(email=User.email))
            try:locked=result.rowcount
            finally:result.close()
            user=User.query(session).where('email',email).first() if locked==1 else None
            try: valid=self.hasher.verify(user.password_hash if user else self.dummy,data.password)
            except (VerificationError,InvalidHashError): valid=False
            if not user or not valid: raise HTTPException(401,'Invalid credentials or verification code')
            if (data.otp is not None and data.recovery_code is not None) or not self.accounts.check_mfa(session,user.id,data.otp,data.recovery_code):
                raise HTTPException(401,{'code':'mfa_required','message':'Verification required or invalid verification code'})
            if self.hasher.check_needs_rehash(user.password_hash): user.password_hash=self.hasher.hash(data.password)
            return user
        @self.router.post('/login',dependencies=[Depends(limited)])
        def login(data:Credentials,request:Request):
            require_json(request)
            account_limit('login',data.email.casefold())
            with db.transaction() as session: return issue(session,authenticate(session,data))
        @self.router.post('/session/login',dependencies=[Depends(limited)])
        def session_login(data:SessionCredentials,request:Request,response:Response):
            require_json(request)
            if request.headers.getlist('authorization'):raise HTTPException(400,'Cookie sign-in required')
            previous=self.sessions.request_token(request)
            account_limit('login',data.email.casefold())
            with db.transaction() as session:
                user=authenticate(session,data)
                return {'csrf_token':self.sessions.create(session,user.id,response,previous,remember=data.remember)}
        @self.router.post('/session/register',status_code=201,dependencies=[Depends(limited)])
        def session_register(data:SessionCredentials,request:Request,response:Response):
            if not spa_sessions:raise HTTPException(404,'SPA authentication disabled')
            require_json(request)
            if request.headers.getlist('authorization'):raise HTTPException(400,'Cookie registration required')
            previous=self.sessions.request_token(request)
            account_limit('register',data.email.casefold())
            validate_new_password(data.password)
            try:
                with db.transaction() as session:
                    user=User.create(session,email=data.email.casefold(),password_hash=self.hasher.hash(data.password))
                    return {'csrf_token':self.sessions.create(session,user.id,response,previous,remember=data.remember)}
            except IntegrityError:raise HTTPException(409,'Account already exists')
        @self.router.get('/session/restore')
        def session_restore(request:Request,response:Response):
            if not spa_sessions:raise HTTPException(404,'SPA authentication disabled')
            response.headers['Cache-Control']='no-store'
            response.headers.add_vary_header('Cookie')
            return self.sessions.restore(request)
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
            headers=request.headers.getlist("authorization")
            challenge={"WWW-Authenticate":"Bearer","Cache-Control":"no-store"}
            if headers and (len(headers)!=1 or not re.fullmatch(r"(?i:Bearer) [A-Za-z0-9_-]{43}",headers[0])):
                raise HTTPException(401,"Invalid bearer credentials",headers=challenge)
            if spa_sessions and not headers and self.sessions.request_token(request) is not None:
                uid=self.sessions.current(request)
                with db.transaction() as session:
                    user=session.get(User,uid)
                    if not user:raise HTTPException(401,'Invalid session')
                    return {'id':user.id,'email':user.email}
            if credentials is None: raise HTTPException(401,'Authentication required',headers=challenge)
            with db.transaction() as session:
                token=session.get(Token,self.digest(credentials.credentials))
                if not token or token.expires<=time.time(): raise HTTPException(401,'Invalid or expired token',headers=challenge)
                user=session.get(User,token.user_id)
                if not user: raise HTTPException(401,'Invalid token',headers=challenge)
                return {'id':user.id,'email':user.email}
        self.current_user=current
        from .auth_guards import default_guards
        self.guards=default_guards(self)
        def password_ok(account,password):
            if account is None:return False
            try: return self.hasher.verify(account.password_hash,password)
            except (VerificationError,InvalidHashError): return False
        @self.router.post('/mfa/enroll/start',dependencies=[Depends(limited)])
        def enroll_start(data:EnrollmentStart,response:Response,user=Depends(current)):
            account_limit("mfa-enroll-start",user["id"])
            if not self.accounts.encryption: raise HTTPException(503,'MFA encryption not configured')
            with db.transaction() as s:
                if _mutation_count(s, update(User).where(User.id==user['id']).values(email=User.email))!=1:
                    raise HTTPException(401,'Invalid credentials')
                account=s.get(User,user['id']); row=s.get(AccountState,user['id'])
                if not password_ok(account,data.password): raise HTTPException(401,'Invalid credentials')
                if row and row.mfa_secret: raise HTTPException(409,'MFA already enabled')
                secret=self.accounts.new_secret()
                action=secrets.token_urlsafe(32)
                _execute_mutation(s, delete(AccountAction).where(AccountAction.user_id==account.id,AccountAction.purpose=='mfa-enroll'))
                s.add(AccountAction(digest=self.digest(action),user_id=account.id,purpose='mfa-enroll',expires=int(time.time())+300))
                version=self.digest(json.dumps([account.email,account.password_hash],separators=(',',':')))
                token=self.accounts.encryption.encrypt(json.dumps({'purpose':'mfa-enrollment','uid':account.id,'secret':secret,'action':action,'version':version}).encode())
                from urllib.parse import quote,urlencode
                uri='otpauth://totp/'+quote('PyWeb:'+account.email,safe='')+'?'+urlencode({'secret':secret,'issuer':'PyWeb','digits':6,'period':30})
                response.headers['Cache-Control']='no-store'
                return {'secret':secret,'otpauth_uri':uri,'enrollment_token':token,'expires_in':300}
        @self.router.post('/mfa/enroll/confirm',dependencies=[Depends(limited)])
        def enroll_finish(data:EnrollmentFinish,response:Response,user=Depends(current)):
            account_limit("mfa-enroll-confirm",user["id"])
            if not self.accounts.encryption: raise HTTPException(503,'MFA encryption not configured')
            from cryptography.fernet import InvalidToken
            try:
                payload=json.loads(self.accounts.encryption.decrypt(data.enrollment_token,ttl=300))
                if set(payload)!={'purpose','uid','secret','action','version'} or payload['purpose']!='mfa-enrollment' or type(payload['uid']) is not int or payload['uid']!=user['id']:
                    raise ValueError('Invalid enrollment')
                if not isinstance(payload['action'],str) or not re.fullmatch(r'[A-Za-z0-9_-]{43}',payload['action']):
                    raise ValueError('Invalid enrollment')
                if not isinstance(payload['secret'],str) or not re.fullmatch(r'[A-Z2-7]{32}',payload['secret']):
                    raise ValueError('Invalid enrollment')
                def confirm_pending(s,uid):
                    import hmac
                    account=s.get(User,uid)
                    if not password_ok(account,data.password):raise HTTPException(401,'Invalid credentials')
                    version=self.digest(json.dumps([account.email,account.password_hash],separators=(',',':')))
                    if not isinstance(payload['version'],str) or not hmac.compare_digest(payload['version'],version):
                        raise ValueError('Account changed')
                    if self.accounts.consume(s,payload['action'],'mfa-enroll')!=uid:
                        raise ValueError('Invalid enrollment owner')
                    _execute_mutation(s, delete(AccountAction).where(AccountAction.user_id==uid,AccountAction.purpose=='mfa-enroll'))
                    return True
                codes=self.accounts.enable_mfa(user['id'],payload['secret'],data.otp,confirm_pending=confirm_pending)
            except (InvalidToken,ValueError,KeyError,TypeError,IntegrityError): raise HTTPException(400,'Invalid enrollment or verification code') from None
            response.headers['Cache-Control']='no-store'
            return {'recovery_codes':codes,'reauthenticate':True}
        @self.router.get('/mfa/recovery/status')
        def recovery_status(user=Depends(current)):
            with db.transaction() as session:
                return {'remaining':RecoveryCodes.count(session,user['id'])}
        @self.router.post('/mfa/recovery/rotate',dependencies=[Depends(limited)])
        def rotate_recovery(data:RecoveryRotation,response:Response,user=Depends(current)):
            account_limit("mfa-recovery-rotate",user["id"])
            with db.transaction() as session:
                uid=user['id']
                if _mutation_count(session, update(User).where(User.id==uid).values(email=User.email))!=1:
                    raise HTTPException(401,'Invalid credentials or verification code')
                row=session.get(AccountState,uid); account=session.get(User,uid)
                valid=password_ok(account,data.password)
                if not valid or not row or not row.mfa_secret or not self.accounts.check_mfa(session,uid,data.otp):
                    raise HTTPException(401,'Invalid credentials or verification code')
                codes=RecoveryCodes.replace(session,uid)
                _execute_mutation(session, delete(Token).where(Token.user_id==uid))
                _execute_mutation(session, delete(BrowserSession).where(BrowserSession.user_id==uid))
                from .account_token_revocation import revoke_personal_tokens
                revoke_personal_tokens(session,uid)
                response.headers['Cache-Control']='no-store'
                return {'recovery_codes':codes, 'reauthenticate':True}
        @self.router.get('/me')
        def me(user=Depends(current)): return user
        @self.router.post('/logout',status_code=204)
        def logout(request:Request,response:Response,credentials:HTTPAuthorizationCredentials|None=Depends(self.bearer),user=Depends(current)):
            if credentials is None:
                self.sessions.revoke(request,response)
                return
            with db.transaction() as session:
                result=session.execute(delete(Token).where(Token.digest==self.digest(credentials.credentials)))
                result.close()
    @staticmethod
    def digest(value): return hashlib.sha256(value.encode()).hexdigest()
