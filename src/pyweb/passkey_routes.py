"""Optional passkey API. Explicitly enable only after validating the real authenticator flow."""
import json
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, delete
from sqlalchemy.exc import IntegrityError
from argon2.exceptions import VerificationError, InvalidHashError
from .auth import User
from .accounts import AccountState
from .passkeys import Passkey

class Enroll(BaseModel):
    password:str=Field(min_length=12,max_length=256)
    otp:str|None=Field(default=None,max_length=6)
class Finish(BaseModel):
    ceremony:str=Field(min_length=1,max_length=128)
    credential:dict
class LoginStart(BaseModel):
    email:str=Field(min_length=3,max_length=254)
class LoginFinish(Finish):
    email:str=Field(min_length=3,max_length=254)

def passkey_router(auth,service):
    router=APIRouter(prefix='/auth/passkeys',tags=['experimental passkeys'])
    def limited(request:Request):
        if not auth.limiter.allow('passkey:'+ (request.client.host if request.client else 'unknown')): raise HTTPException(429,'Too many attempts')
    def failure(): return HTTPException(400,'Passkey ceremony failed')
    def eligible(email):
        with auth.db.transaction() as s:
            user=User.query(s).where('email',email.casefold()).first()
            state=s.get(AccountState,user.id) if user else None
            # A passkey is not an alternative to existing password+TOTP policy in this preview.
            if not user or (state and state.mfa_secret): raise failure()
            return user.id
    def options(result,response):
        response.headers['Cache-Control']='no-store'
        token,body=result;return {'ceremony':token,'options':json.loads(body)}
    @router.post('/enroll/start',dependencies=[Depends(limited)])
    def start(data:Enroll,response:Response,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            row=s.get(User,user['id'])
            try: valid=auth.hasher.verify(row.password_hash,data.password)
            except (VerificationError,InvalidHashError): valid=False
            if not valid or not auth.accounts.check_mfa(s,user['id'],data.otp): raise HTTPException(401,'Reauthentication required')
        return options(service.registration_options(user['id'],user['email']),response)
    @router.post('/enroll/finish',dependencies=[Depends(limited)])
    def finish(data:Finish,response:Response,user=Depends(auth.current_user)):
        if len(json.dumps(data.credential))>65536: raise failure()
        try: key=service.register(user['id'],data.ceremony,data.credential)
        except (ValueError,KeyError,TypeError,IntegrityError): raise failure() from None
        response.headers['Cache-Control']='no-store';return {'id':key}
    @router.get('')
    def list_keys(user=Depends(auth.current_user)):
        with auth.db.transaction() as s: return [{'id':row.id} for row in s.scalars(select(Passkey).where(Passkey.user_id==user['id']))]
    @router.post('/login/start',dependencies=[Depends(limited)])
    def login_start(data:LoginStart,response:Response):
        try:return options(service.authentication_options(eligible(data.email)),response)
        except ValueError:raise failure() from None
    @router.post('/login/finish',dependencies=[Depends(limited)])
    def login_finish(data:LoginFinish,request:Request,response:Response):
        if len(json.dumps(data.credential))>65536: raise failure()
        uid=eligible(data.email)
        try: service.authenticate(uid,data.ceremony,data.credential)
        except (ValueError,KeyError,TypeError):raise failure() from None
        with auth.db.transaction() as s:
            state=s.get(AccountState,uid)
            if not s.get(User,uid) or (state and state.mfa_secret): raise failure()
            csrf=auth.sessions.create(s,uid,response,request.cookies.get(auth.sessions.cookie))
        return {'csrf_token':csrf}
    @router.delete('/{key}',status_code=204,dependencies=[Depends(limited)])
    def remove(key:str, data:Enroll,user=Depends(auth.current_user)):
        with auth.db.transaction() as s:
            row=s.get(User,user['id'])
            try: valid=auth.hasher.verify(row.password_hash,data.password)
            except (VerificationError,InvalidHashError): valid=False
            if not valid or not auth.accounts.check_mfa(s,user['id'],data.otp): raise HTTPException(401,'Reauthentication required')
            if s.execute(delete(Passkey).where(Passkey.id==key,Passkey.user_id==user['id'])).rowcount!=1: raise HTTPException(404,'Credential not found')
    return router
