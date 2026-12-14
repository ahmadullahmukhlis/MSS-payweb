"""Short-lived recent-authentication grants bound to a browser session."""
import hashlib,hmac,time
from fastapi import APIRouter,Depends,HTTPException,Request,Response
from argon2.exceptions import VerificationError,InvalidHashError
from .auth import User
from .fortify import Confirm
from .security import Signer,digest
from .accounts import AccountState

class RecentConfirmation:
    def __init__(self,auth,key,*,ttl=300,limiter=None):
        if type(ttl) is not int or not 30<=ttl<=900:raise ValueError("Invalid confirmation TTL")
        self.auth,self.signer,self.ttl=auth,Signer(key),ttl
        self.key=key
        self.limiter=auth.limiter if limiter is None else limiter
        if not callable(getattr(self.limiter,"allow",None)):raise TypeError("Limiter required")
    def _binding(self,uid,raw,user,state):
        # Invalidate grants after password or MFA configuration changes.
        value="|".join((str(uid),digest(raw),user.password_hash,str(state.mfa_secret if state else None)))
        return hmac.new(self.key,value.encode(),hashlib.sha256).hexdigest()
    def issue(self,uid,raw,data):
        if self.limiter.allow("recent-confirm:"+str(uid)) is not True:raise HTTPException(429,"Too many attempts")
        with self.auth.db.transaction() as s:
            user=s.get(User,uid)
            try:valid=self.auth.hasher.verify(user.password_hash if user else self.auth.dummy,data.password)
            except (VerificationError,InvalidHashError):valid=False
            if not user or not valid or not self.auth.accounts.check_mfa(s,uid,data.otp,data.recovery_code):
                raise HTTPException(403,"Confirmation failed")
            state=s.get(AccountState,uid)
            return self.signer.sign(["recent",uid,self._binding(uid,raw,user,state)],ttl=self.ttl)
    def verify(self,uid,raw,grant):
        if not isinstance(grant,str) or len(grant)>1024:return False
        try:data=self.signer.verify(grant)
        except (ValueError,TypeError,IndexError):return False
        if not isinstance(data,list) or len(data)!=3 or data[:2]!=["recent",uid] or not isinstance(data[2],str):return False
        with self.auth.db.transaction() as s:
            user=s.get(User,uid);state=s.get(AccountState,uid)
            return user is not None and hmac.compare_digest(data[2],self._binding(uid,raw,user,state))
    def require(self):
        current=self.auth.guards.require("web")
        def dependency(request:Request,user=Depends(current)):
            headers=request.headers.getlist("X-Recent-Confirmation")
            raw=request.cookies.get(self.auth.sessions.cookie,"")
            if len(headers)!=1 or not raw or not self.verify(user["id"],raw,headers[0]):
                raise HTTPException(403,"Recent authentication required",headers={"Cache-Control":"no-store"})
            return user
        return dependency
    def router(self):
        current=self.auth.guards.require("web")
        router=APIRouter(prefix="/account")
        @router.post("/confirm-recent")
        def confirm(data:Confirm,request:Request,response:Response,user=Depends(current)):
            response.headers["Cache-Control"]="no-store"
            return {"confirmation":self.issue(user["id"],request.cookies[self.auth.sessions.cookie],data),"expires_in":self.ttl}
        return router
