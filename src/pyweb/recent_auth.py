"""Short-lived signed proofs tied to a live authenticated credential."""
import hashlib
import hmac
import json
import re
import time
import secrets
from fastapi import Depends, HTTPException, Request
from sqlalchemy import select
from .security import Signer, BrowserSession, digest
from .auth import User, Token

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
        return kind+":"+digest(raw)

    def version(self,account):
        # An email change must invalidate confirmation even when a trusted
        # administrative integration changed email without rotating passwords.
        value=json.dumps([account.email,account.password_hash],ensure_ascii=True,separators=(",",":"))
        return hashlib.sha256(value.encode()).hexdigest()

    def issue(self,request,account):
        if type(account.id) is not int or not 1<=account.id<2**63:raise ValueError("Invalid account")
        return self.signer.sign_for("recent-auth",{"uid":account.id,"credential":self.binding(request),"version":self.version(account),"until":int(time.time())+self.ttl},ttl=self.ttl)

    def status(self,request,user):
        denied={"confirmed":False,"expires_in":0}
        values=request.headers.getlist("x-recent-auth")
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63 or len(values)!=1 or not 1<=len(values[0])<=4096:return denied
        try:
            payload=self.signer.verify_object("recent-auth",values[0])
            if set(payload)!={"uid","credential","version","until"} or type(payload["uid"]) is not int or payload["uid"]!=uid:
                return denied
            binding=self.binding(request)
            if not isinstance(payload["credential"],str) or not hmac.compare_digest(payload["credential"],binding):return denied
            now=int(time.time())
            if type(payload["until"]) is not int:return denied
            remaining=payload["until"]-now
            if not 0<remaining<=self.ttl:return denied
            kind,key=binding.split(":",1)
            model=Token if kind=="bearer" else BrowserSession
            with self.auth.db.transaction() as session:
                result=session.execute(select(User,model).join(model,model.user_id==User.id).where(
                    User.id==uid,model.digest==key,model.expires>now)).first()
                if result is None:return denied
                account,credential=result
                if not isinstance(payload["version"],str) or not hmac.compare_digest(payload["version"],self.version(account)):return denied
                if kind=="session" and request.method not in ("GET","HEAD","OPTIONS"):
                    csrf=request.headers.getlist("x-csrf-token")
                    if len(csrf)!=1 or not re.fullmatch(r"[A-Za-z0-9_-]{43}",csrf[0]) or not hmac.compare_digest(credential.csrf,digest(csrf[0])):return denied
                remaining=min(payload["until"],credential.expires)-int(time.time())
                return {"confirmed":True,"expires_in":remaining} if remaining>0 else denied
        except (ValueError,KeyError,TypeError,HTTPException):
            return denied

    def dependency(self):
        def recent(request:Request,user=Depends(self.auth.current_user)):
            if not self.status(request,user)["confirmed"]:
                raise HTTPException(403,{"code":"password_confirmation_required","message":"Confirm your password to continue"})
            return user
        return recent
