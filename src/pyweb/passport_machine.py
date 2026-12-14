"""Opt-in machine-to-machine credentials, separate from user OAuth sessions."""
import base64, hmac, re, secrets, time
from dataclasses import dataclass, field
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import JSONResponse
from sqlalchemy import String, Integer, delete
from sqlalchemy.orm import Mapped, mapped_column
from starlette.concurrency import run_in_threadpool
from .database import Model
from .oauth import form, error, invalid_client, SAFE
from .security import digest

class MachineGrant(Model):
    __tablename__="pyweb_machine_grants"
    digest:Mapped[str]=mapped_column(String(64),primary_key=True)
    client_id:Mapped[str]=mapped_column(String(128),index=True)
    scopes:Mapped[str]=mapped_column(String(1024))
    expires:Mapped[int]=mapped_column(Integer,index=True)

@dataclass(frozen=True)
class MachineClient:
    secret_digest:str=field(repr=False)
    scopes:frozenset[str]
    def __post_init__(self):
        if not re.fullmatch(r"[a-f0-9]{64}",self.secret_digest):
            raise ValueError("Expected a high entropy secret digest")
        if not isinstance(self.scopes,frozenset) or not self.scopes or len(self.scopes)>16 or any(
            not isinstance(s,str) or not re.fullmatch(r"[a-zA-Z0-9:._-]{1,64}",s) for s in self.scopes):
            raise ValueError("Invalid machine scopes")

class MachineCredentials:
    def __init__(self,db,clients,limiter,*,ttl=300):
        self.db,self.clients,self.limiter=db,dict(clients),limiter
        if type(ttl) is not int or not 1<=ttl<=900:
            raise ValueError("Invalid token lifetime")
        self.ttl=ttl
        if any(not re.fullmatch(r"[A-Za-z0-9_-]{1,128}",k) or not isinstance(v,MachineClient) for k,v in self.clients.items()):
            raise ValueError("Invalid machine clients")
        self.router=APIRouter(prefix="/oauth/machine")

        @self.router.post("/token")
        async def token(request:Request):
            if not self.limiter.allow("machine:"+(request.client.host if request.client else "unknown")):
                return error("rate_limited",429)
            try: data=await form(request)
            except (ValueError,UnicodeError): return error("invalid_request")
            if data.get("grant_type")!="client_credentials": return error("unsupported_grant_type")
            if set(data)-{"grant_type","scope"}: return error("invalid_request")
            client=self.authenticate(request)
            if client is None: return invalid_client()
            client_id,config=client
            scopes=frozenset(data.get("scope","").split())
            if not scopes or not scopes<=config.scopes: return error("invalid_scope")
            result=await run_in_threadpool(self.issue,client_id,scopes)
            return JSONResponse(result,headers=SAFE)

        @self.router.post("/revoke")
        async def revoke(request:Request):
            if not self.limiter.allow("machine:"+(request.client.host if request.client else "unknown")):
                return error("rate_limited",429)
            try: data=await form(request)
            except (ValueError,UnicodeError): return error("invalid_request")
            client=self.authenticate(request)
            if client is None: return invalid_client()
            if set(data)!={"token"} or not 1<=len(data["token"])<=256: return error("invalid_request")
            await run_in_threadpool(self.revoke,client[0],data["token"])
            return JSONResponse({},headers=SAFE)

    def authenticate(self,request):
        values=request.headers.getlist("authorization")
        if len(values)!=1 or len(values[0])>2048: return None
        scheme,_,value=values[0].partition(" ")
        if scheme.lower()!="basic": return None
        try: client_id,sep,secret=base64.b64decode(value,validate=True).decode("ascii").partition(":")
        except (ValueError,UnicodeError): return None
        if not sep or not re.fullmatch(r"[A-Za-z0-9_-]{43,128}",secret): return None
        client=self.clients.get(client_id)
        if client is None or not hmac.compare_digest(client.secret_digest,digest(secret)): return None
        return client_id,client

    def issue(self,client_id,scopes):
        scopes=frozenset(scopes)
        if client_id not in self.clients or not scopes or not scopes<=self.clients[client_id].scopes:
            raise ValueError("Invalid scope")
        raw="m2m_"+secrets.token_urlsafe(32)
        scope=" ".join(sorted(scopes))
        with self.db.transaction() as s:
            s.add(MachineGrant(digest=digest(raw),client_id=client_id,scopes=scope,expires=int(time.time())+self.ttl))
        return {"access_token":raw,"token_type":"Bearer","expires_in":self.ttl,"scope":scope}

    def revoke(self,client_id,token):
        with self.db.transaction() as s:
            s.execute(delete(MachineGrant).where(MachineGrant.digest==digest(token),MachineGrant.client_id==client_id))

    def prune(self):
        with self.db.transaction() as s:
            return s.execute(delete(MachineGrant).where(MachineGrant.expires<=int(time.time()))).rowcount

    def require(self,*required):
        wanted=frozenset(required)
        if not wanted: raise ValueError("Explicit scope required")
        def dependency(request:Request):
            headers=request.headers.getlist("authorization")
            scheme,_,raw=headers[0].partition(" ") if len(headers)==1 else ("","","")
            if scheme.lower()!="bearer" or not re.fullmatch(r"m2m_[A-Za-z0-9_-]{43}",raw):
                raise HTTPException(401,"Invalid machine token",headers={**SAFE,"WWW-Authenticate":"Bearer"})
            with self.db.transaction() as s:
                grant=s.get(MachineGrant,digest(raw))
                if not grant or grant.expires<=time.time() or grant.client_id not in self.clients:
                    raise HTTPException(401,"Invalid machine token",headers=SAFE)
                granted=frozenset(grant.scopes.split()) & self.clients[grant.client_id].scopes
                if not wanted<=granted: raise HTTPException(403,"Insufficient scope",headers=SAFE)
                return {"client_id":grant.client_id,"scopes":sorted(granted)}
        return dependency
