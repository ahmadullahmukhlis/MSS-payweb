"""Short-lived signed proofs tied to the live authenticated credential."""
import hashlib
import hmac
import re
import time
import secrets
from fastapi import Depends, HTTPException, Request
from .security import Signer
from .auth import User

class RecentAuthentication:
    def __init__(self, auth, *, key=None, ttl=300):
        if type(ttl) is not int or not 30<=ttl<=900:
            raise ValueError("Invalid confirmation lifetime")
        self.auth=auth
        self.ttl=ttl
        self.signer=Signer(secrets.token_bytes(32) if key is None else key)

    def binding(self,request):
        headers=request.headers.getlist("authorization")
        if headers:
            match=re.fullmatch(r"Bearer ([A-Za-z0-9_-]{43})",headers[0],re.I) if len(headers)==1 else None
            if not match:raise HTTPException(401,"Invalid credentials")
            kind,raw="bearer",match[1]
        else:
            raw=request.cookies.get(self.auth.sessions.cookie,"")
            if not re.fullmatch(r"[A-Za-z0-9_-]{43}",raw):raise HTTPException(401,"Invalid credentials")
            kind="session"
        return kind+":"+hashlib.sha256(raw.encode()).hexdigest()

    def version(self,account):
        return hashlib.sha256(account.password_hash.encode()).hexdigest()

    def issue(self,request,account):
        return self.signer.sign_for("recent-auth",{"uid":account.id,"credential":self.binding(request),"version":self.version(account),"until":int(time.time())+self.ttl},ttl=self.ttl)

    def status(self,request,user):
        values=request.headers.getlist("x-recent-auth")
        if len(values)!=1 or len(values[0])>4096:return {"confirmed":False,"expires_in":0}
        try:
            payload=self.signer.verify_object("recent-auth",values[0])
            if payload["uid"]!=user["id"] or not hmac.compare_digest(payload["credential"],self.binding(request)):
                raise ValueError("Credential mismatch")
            remaining=payload["until"]-int(time.time())
            if type(remaining) is not int or not 0<remaining<=self.ttl:raise ValueError("Expired confirmation")
            with self.auth.db.transaction() as session:
                account=session.get(User,user["id"])
                if not account or not hmac.compare_digest(payload["version"],self.version(account)):
                    raise ValueError("Account changed")
            return {"confirmed":True,"expires_in":remaining}
        except (ValueError,KeyError,TypeError,HTTPException):
            return {"confirmed":False,"expires_in":0}

    def dependency(self):
        def recent(request:Request,user=Depends(self.auth.current_user)):
            if not self.status(request,user)["confirmed"]:
                raise HTTPException(403,{"code":"password_confirmation_required","message":"Confirm your password to continue"})
            return user
        return recent
