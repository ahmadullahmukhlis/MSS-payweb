"""Reviewed, scoped and atomic failed-job retry batches."""
from dataclasses import dataclass,field,asdict
from hashlib import sha256
import hmac
import json
import time
from sqlalchemy import select,update
from .queue import Job
from .queue_authorized_failed_job_retry import validate_retry_ids
from .security import Signer
from .orm_tools import sync_call

_PURPOSE="queue-reviewed-retry-v1"

class RetryConflict(RuntimeError):
    pass

@dataclass(frozen=True)
class RetrySnapshot:
    id:int
    name:str
    state:str
    attempts:int
    available:int
    payload:str=field(repr=False)
    error:str|None=field(repr=False)
    lease_until:int|None
    lease_token:str|None=field(repr=False)
    group_id:str|None
    chain_step:int|None

    def eligible(self):
        return self.state=="failed" and self.group_id is None and self.chain_step is None

class ReviewedRetries:
    """An explicit administrative retry operation for standalone jobs.

    Signed approvals bind exact row values, actor scope and delay. The
    authorization callback receives a frozen snapshot, including private
    payload and error for trusted policy evaluation, never an ORM object.
    Value-based comparisons do not protect against identical-value ABA.
    Retrying a failed job may repeat side effects; handlers must be idempotent.
    """
    def __init__(self,queue,key,*,namespace,scope,ttl=300,clock=time.time):
        if not isinstance(namespace,str) or not 1<=len(namespace.encode())<=128 or not callable(scope) or not callable(clock):
            raise ValueError("Invalid retry scope")
        if type(ttl) is not int or not 1<=ttl<=3600:raise ValueError("Invalid review lifetime")
        self.queue=queue;self.signer=Signer(key);self.namespace=namespace
        self.scope=scope;self.ttl=ttl;self.clock=clock

    @staticmethod
    def _delay(delay):
        if type(delay) is not int or not 0<=delay<=365*86400:raise ValueError("Invalid retry delay")
        return delay

    def _scope(self,actor):
        if actor is None:raise PermissionError("Retry denied")
        scope=sync_call(self.scope,actor)
        if not isinstance(scope,str) or not 1<=len(scope.encode())<=512:raise PermissionError("Retry denied")
        return self._digest([self.namespace,scope])

    def _digest(self,value):
        raw=json.dumps(value,ensure_ascii=False,allow_nan=False,sort_keys=True,separators=(",",":")).encode()
        return hmac.new(self.signer.key,b"pyweb-reviewed-retry-v1:"+raw,sha256).hexdigest()

    def _load(self,session,ids,actor,authorize):
        if not callable(authorize):raise PermissionError("Retry denied")
        fields=tuple(RetrySnapshot.__dataclass_fields__)
        stmt=select(*(getattr(Job,k) for k in fields)).where(Job.id.in_(ids))
        rows={row[0]:RetrySnapshot(*row) for row in session.execute(stmt)}
        selected=[]
        for identity in ids:
            row=rows.get(identity)
            if row is None or sync_call(authorize,actor,row) is not True:
                raise PermissionError("Retry denied")
            selected.append(row)
        return tuple(selected)

    def _claims(self,scope,rows,delay):
        return {"scope":scope,"delay":delay,"ids":[r.id for r in rows],
                "fingerprint":self._digest([asdict(r) for r in rows])}

    def review(self,ids,*,actor,authorize,delay=0):
        ids=validate_retry_ids(ids);delay=self._delay(delay);scope=self._scope(actor)
        with self.queue.db.transaction() as session:
            rows=self._load(session,ids,actor,authorize)
            items=tuple({"id":r.id,"handler":r.name,"attempts":r.attempts,"eligible":r.eligible() and self.queue.registered(r.name)} for r in rows)
            ready=all(r["eligible"] for r in items)
            token=self.signer.sign_for(_PURPOSE,self._claims(scope,rows,delay),ttl=self.ttl) if ready else None
        return {"ready":ready,"items":items,"delay":delay,"token":token}

    def _verify(self,token):
        if not isinstance(token,str) or not 1<=len(token)<=8192:raise ValueError("Invalid retry approval")
        claims=self.signer.verify_for(_PURPOSE,token)
        if not isinstance(claims,dict) or set(claims)!={"scope","delay","ids","fingerprint"}:raise ValueError("Invalid retry approval")
        return claims,validate_retry_ids(claims["ids"]),self._delay(claims["delay"])

    def execute(self,token,*,actor,authorize,confirmed=False):
        if confirmed is not True:raise PermissionError("Retry confirmation required")
        claims,ids,delay=self._verify(token)
        scope=self._scope(actor)
        if claims["scope"]!=scope:raise PermissionError("Retry denied")
        with self.queue.db.transaction() as session:
            rows=self._load(session,ids,actor,authorize)
            if self._claims(scope,rows,delay)!=claims or any(not r.eligible() or not self.queue.registered(r.name) for r in rows):
                raise RetryConflict("Reviewed retry state changed")
            stamp=self.clock()
            if type(stamp) not in (int,float) or not 0<=stamp<2**63 or int(stamp)+delay>=2**63:raise ValueError("Invalid retry clock")
            available=int(stamp)+delay
            for row in sorted(rows,key=lambda r:r.id):
                conditions=tuple(getattr(Job,k)==v for k,v in asdict(row).items())
                stmt=update(Job).where(*conditions).values(state="pending",attempts=0,error=None,available=available,lease_until=None,lease_token=None)
                if session.execute(stmt).rowcount!=1:raise RetryConflict("Reviewed retry state changed")
        return {"retried":ids,"count":len(ids),"available":available}

    def router(self,current_user,authorize,*,prefix="/queue/reviewed-retries"):
        from fastapi import APIRouter,Depends,HTTPException,Request
        from fastapi.responses import JSONResponse
        from starlette.concurrency import run_in_threadpool
        from .http_json_body_strict import strict_json_dependency
        if not callable(current_user) or not callable(authorize) or not isinstance(prefix,str) or not prefix.startswith("/") or prefix.endswith("/"):
            raise ValueError("Invalid retry route")
        read=strict_json_dependency(max_bytes=16384)
        router=APIRouter(prefix=prefix)
        private={"Cache-Control":"private, no-store"}
        async def run(request,actor,operation):
            if actor is None:raise HTTPException(401,"Authentication required",headers=private)
            value=await read(request)
            try:
                if not isinstance(value,dict):raise ValueError()
                if operation=="review":
                    if set(value)!={"ids","delay"}:raise ValueError()
                    result=await run_in_threadpool(self.review,value["ids"],actor=actor,authorize=authorize,delay=value["delay"])
                else:
                    if set(value)!={"token","confirmed"}:raise ValueError()
                    result=await run_in_threadpool(self.execute,value["token"],actor=actor,authorize=authorize,confirmed=value["confirmed"])
            except PermissionError:raise HTTPException(403,"Retry denied",headers=private) from None
            except RetryConflict:raise HTTPException(409,"Retry review changed",headers=private) from None
            except ValueError:raise HTTPException(422,"Invalid retry review",headers=private) from None
            return JSONResponse(result,headers=private)
        @router.post("/review")
        async def review(request:Request,actor=Depends(current_user)):
            return await run(request,actor,"review")
        @router.post("/execute")
        async def execute(request:Request,actor=Depends(current_user)):
            return await run(request,actor,"execute")
        return router
