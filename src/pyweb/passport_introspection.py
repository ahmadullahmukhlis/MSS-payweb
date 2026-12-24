"""Private machine-token introspection for the issuing confidential client."""
import re,time
from sqlalchemy import delete,select
from fastapi import APIRouter,Request
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool
from .oauth import form,error,invalid_client,SAFE
from .passport_machine import MachineGrant,MachineCredentials
from .security import digest
def introspect(service,client,raw):
    if client not in service.clients or not isinstance(raw,str) or not re.fullmatch(r"m2m_[A-Za-z0-9_-]{43}",raw):return {"active":False}
    with service.db.transaction() as s:
        row=s.get(MachineGrant,digest(raw))
        if row is None or row.client_id!=client or row.expires<=time.time():return {"active":False}
        scopes=set(row.scopes.split())&service.clients[client].scopes
        if not scopes:return {"active":False}
        return {"active":True,"client_id":client,"scope":" ".join(sorted(scopes)),"exp":row.expires,"token_type":"Bearer"}
def revoke_client(service,client):
    if client not in service.clients:raise ValueError("Unknown client")
    with service.db.transaction() as s:return s.execute(delete(MachineGrant).where(MachineGrant.client_id==client)).rowcount
def introspection_router(service):
    if not isinstance(service,MachineCredentials):raise TypeError("Machine credentials required")
    router=APIRouter(prefix="/oauth/machine")
    @router.post("/introspect")
    async def inspect(request:Request):
        if service.limiter.allow("machine-inspect:"+(request.client.host if request.client else "unknown")) is not True:return error("rate_limited",429)
        client=service.authenticate(request)
        if client is None:return invalid_client()
        try:data=await form(request)
        except (ValueError,UnicodeError):return error("invalid_request")
        if set(data)!={"token"} or not 1<=len(data["token"])<=256:return error("invalid_request")
        return JSONResponse(await run_in_threadpool(introspect,service,client[0],data["token"]),headers=SAFE)
    return router


def introspect_many(service,client,tokens,*,maximum=100,now=None):
    """Inspect one authenticated client's credentials without exposing digests.

    Preserve input order and duplicate positions; malformed or foreign tokens
    are indistinguishable from expired or revoked tokens.
    """
    from itertools import islice
    if not isinstance(service,MachineCredentials):
        raise TypeError("Machine credentials required")
    if type(maximum) is not int or not 1<=maximum<=100 or isinstance(tokens,(str,bytes)):
        raise ValueError("Invalid introspection inventory")
    rows=tuple(islice(tokens,maximum+1))
    if len(rows)>maximum:
        raise ValueError("Introspection budget exceeded")
    stamp=int(time.time()) if now is None else now
    if type(stamp) is not int or not 0<=stamp<2**63:
        raise ValueError("Invalid timestamp")
    if not isinstance(client,str) or client not in service.clients:
        return tuple({"active":False} for _ in rows)
    keys=[digest(raw) if isinstance(raw,str) and re.fullmatch(r"m2m_[A-Za-z0-9_-]{43}",raw) else None for raw in rows]
    wanted={key for key in keys if key is not None}
    if not wanted:
        return tuple({"active":False} for _ in rows)
    configured=service.clients[client].scopes
    found={}
    with service.db.transaction() as session:
        grants=session.scalars(select(MachineGrant).where(
            MachineGrant.digest.in_(wanted),MachineGrant.client_id==client,MachineGrant.expires>stamp))
        for grant in grants:
            scopes=set(grant.scopes.split())&configured
            if scopes:
                found[grant.digest]={"active":True,"client_id":client,"scope":" ".join(sorted(scopes)),
                                     "exp":grant.expires,"token_type":"Bearer"}
    return tuple(dict(found.get(key,{"active":False})) for key in keys)
