"""Optional passkey API. Explicitly enable only after validating the real authenticator flow."""
import json
import hashlib
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field, ConfigDict
from .fortify import AccountRoute
from sqlalchemy import select, delete, update
from .passkeys import Ceremony
from sqlalchemy.exc import IntegrityError
from argon2.exceptions import VerificationError, InvalidHashError
from .auth import User
from .accounts import AccountState
from .passkeys import Passkey

class Payload(BaseModel):
    model_config=ConfigDict(strict=True,extra="forbid")
class Enroll(Payload):
    password:str=Field(min_length=12,max_length=256)
    otp:str|None=Field(default=None,min_length=6,max_length=6,pattern=r"^[0-9]{6}$")
    recovery_code:str|None=Field(default=None,min_length=1,max_length=32)
class Finish(Payload):
    ceremony:str=Field(min_length=43,max_length=43,pattern=r"^[A-Za-z0-9_-]+$")
    credential:dict
class LoginStart(Payload):
    email:str=Field(min_length=3,max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
class LoginFinish(Finish):
    email:str=Field(min_length=3,max_length=254,pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")

def passkey_router(auth,service):
    class PasskeyRoute(AccountRoute):
        async def admit_request(self,request):
            if self.path.endswith(("/auth/passkeys/login/start","/auth/passkeys/login/finish")):
                from starlette.concurrency import run_in_threadpool
                await run_in_threadpool(limited,request)
                require_login(request)
    router=APIRouter(prefix='/auth/passkeys',tags=['experimental passkeys'],route_class=PasskeyRoute)
    def admit(backend,key):
        if backend.allow(key) is True:return
        headers={}
        retry=getattr(backend,"retry_after",None)
        if callable(retry):
            delay=retry(key)
            if type(delay) is int and delay>0:headers["Retry-After"]=str(delay)
        raise HTTPException(429,"Too many attempts",headers=headers)
    def limited(request:Request):
        admit(auth.limiter,"passkey:"+ (request.client.host if request.client else "unknown"))
    def account(action,identity):
        key=hashlib.sha256(str(identity).encode()).hexdigest()
        admit(auth.account_limiter,"passkey:"+action+":"+key)
    def failure(): return HTTPException(400,'Passkey ceremony failed')
    def require_login(request):
        if getattr(auth,"spa_sessions",True) is not True:raise HTTPException(404,"SPA authentication disabled")
        content=request.headers.getlist("content-type")
        if len(content)!=1 or content[0].split(";",1)[0].strip().lower()!="application/json":
            raise HTTPException(415,"JSON required")
        if request.headers.getlist("authorization"):raise HTTPException(400,"Cookie sign-in required")
    @router.get('/capabilities')
    def capabilities():
        return {"enrollment":True,"browser_login":getattr(auth,"spa_sessions",True) is True,"separate_mfa_supported":False}
    def credential(data):
        try:
            if len(json.dumps(data,allow_nan=False).encode("utf-8"))>65536:raise ValueError()
        except (ValueError,TypeError,UnicodeError,RecursionError):
            raise failure() from None
    def eligible(email):
        with auth.db.transaction() as s:
            user=User.query(s).where('email',email.casefold()).first()
            state=s.get(AccountState,user.id) if user else None
            # A passkey is not an alternative to existing password+TOTP policy in this preview.
            if not user or (state and state.mfa_secret): raise failure()
            return user.id,service._account_version(s,user.id)
    def options(result,response):
        response.headers['Cache-Control']='no-store'
        token,body=result;return {'ceremony':token,'options':json.loads(body)}
    @router.post('/enroll/start',dependencies=[Depends(limited)])
    def start(data:Enroll,response:Response,user=Depends(auth.current_user)):
        account("enroll-start",user["id"])
        with auth.db.transaction() as s:
            if s.execute(update(User).where(User.id==user['id']).values(email=User.email)).rowcount!=1:
                raise HTTPException(401,'Reauthentication required')
            row=s.get(User,user['id'])
            try: valid=auth.hasher.verify(row.password_hash if row else auth.dummy,data.password)
            except (VerificationError,InvalidHashError): valid=False
            if not row or not valid or not auth.accounts.check_mfa(s,user['id'],data.otp,data.recovery_code): raise HTTPException(401,'Reauthentication required')
            version=service._account_version(s,user['id'])
            email=row.email
        try:return options(service.registration_options(user['id'],email,version=version),response)
        except ValueError:raise failure() from None
    @router.post('/enroll/finish',dependencies=[Depends(limited)])
    def finish(data:Finish,response:Response,user=Depends(auth.current_user)):
        account("enroll-finish",user["id"])
        credential(data.credential)
        try: key=service.register(user['id'],data.ceremony,data.credential,bound=True)
        except (ValueError,KeyError,TypeError,IntegrityError): raise failure() from None
        response.headers['Cache-Control']='no-store';return {'id':key}
    @router.get('')
    def list_keys(user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            rows=list(s.scalars(select(Passkey.id).where(Passkey.user_id==user['id']).order_by(Passkey.id).limit(101)))
            if len(rows)>100:raise HTTPException(409,'Passkey inventory unavailable')
            return [{'id':key} for key in rows]
    @router.post('/login/start')
    def login_start(data:LoginStart,response:Response,request:Request):
        require_login(request)
        account("login",data.email.casefold())
        try:
            uid,version=eligible(data.email)
            return options(service.authentication_options(uid,version=version),response)
        except ValueError:raise failure() from None
    @router.post('/login/finish')
    def login_finish(data:LoginFinish,request:Request,response:Response):
        require_login(request)
        account("login",data.email.casefold())
        previous=auth.sessions.request_token(request)
        credential(data.credential)
        uid,_=eligible(data.email)
        def create_session(s,identity):
            state=s.get(AccountState,identity)
            user=s.get(User,identity)
            if not user or user.email.casefold()!=data.email.casefold() or (state and state.mfa_secret):
                raise failure()
            return auth.sessions.create(s,identity,response,previous)
        try:
            csrf=service.authenticate(uid,data.ceremony,data.credential,bound=True,on_verified=create_session)
        except (ValueError,KeyError,TypeError,IntegrityError):raise failure() from None
        return {'csrf_token':csrf}
    @router.delete('/{key}',status_code=204,dependencies=[Depends(limited)])
    def remove(key:str, data:Enroll,user=Depends(auth.current_user)):
        import re
        account("remove",user["id"])
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,1024}",key):raise HTTPException(422,"Invalid passkey identity")
        with auth.db.transaction() as s:
            if s.execute(update(User).where(User.id==user['id']).values(email=User.email)).rowcount!=1:
                raise HTTPException(401,'Reauthentication required')
            row=s.get(User,user['id'])
            try: valid=auth.hasher.verify(row.password_hash if row else auth.dummy,data.password)
            except (VerificationError,InvalidHashError): valid=False
            if not row or not valid or not auth.accounts.check_mfa(s,user['id'],data.otp,data.recovery_code): raise HTTPException(401,'Reauthentication required')
            if s.execute(delete(Passkey).where(Passkey.id==key,Passkey.user_id==user['id'])).rowcount!=1: raise HTTPException(404,'Credential not found')
            s.execute(delete(Ceremony).where(Ceremony.user_id==user['id'],Ceremony.purpose=='login'))
    return router
