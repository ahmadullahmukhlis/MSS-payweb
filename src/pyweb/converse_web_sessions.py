"""Owner-scoped web chat transport using the application database and queue.

The mounting application supplies authentication, admission and CSRF protection
for cookie-authenticated mutations. The reply generator must be read-only or
idempotent: queue retries can run it more than once. History is private data.
"""
import secrets
import re
from dataclasses import dataclass
from sqlalchemy import String,Text,Integer,select,update,delete,tuple_
from sqlalchemy.orm import Mapped,mapped_column
from fastapi import APIRouter,Depends,HTTPException,Response,Request
from pydantic import BaseModel,ConfigDict,Field

from .database import Model
from .queue import Queue
from .orm_tools import sync_call
from .storage_atomic_json_document import document_bytes,document_decode


class WebConversation(Model):
    __tablename__="pyweb_web_conversations"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    owner:Mapped[str]=mapped_column(String(160),index=True)
    revision:Mapped[int]=mapped_column(Integer,nullable=False)
    history:Mapped[str]=mapped_column(Text,nullable=False)
    pending:Mapped[str|None]=mapped_column(String(32),nullable=True)
    __hidden__=("history","owner","pending")


def _identity(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-f0-9]{32}",value):
        raise ValueError("Invalid conversation identity")
    return value


def _owner(value):
    if not isinstance(value,str) or not 1<=len(value)<=160 or any(ord(c)<33 or ord(c)==127 for c in value):
        raise ValueError("Invalid conversation owner")
    return value


def _message(value):
    if not isinstance(value,str) or not value.strip() or len(value)>12000 or len(value.encode("utf-8"))>12000:
        raise ValueError("Invalid chat message")
    return value


class ConversationConflict(RuntimeError):
    pass


@dataclass(frozen=True)
class Conversation:
    id:str
    revision:int
    pending:bool
    messages:tuple


class WebConversations:
    def __init__(self,queue,job_name,*,max_messages=64,max_bytes=262144):
        if not isinstance(queue,Queue) or not isinstance(job_name,str) or not job_name.strip() or len(job_name)>200:
            raise ValueError("Expected queue and handler name")
        if type(max_messages) is not int or not 2<=max_messages<=256 or max_messages%2:
            raise ValueError("Invalid history limit")
        if type(max_bytes) is not int or not 131072<=max_bytes<=1048576:
            raise ValueError("Invalid history budget")
        self.queue,self.job_name=queue,job_name
        self.max_messages,self.max_bytes=max_messages,max_bytes

    def _decode(self,raw):
        rows=document_decode(raw.encode("utf-8"),maximum=self.max_bytes)
        if not isinstance(rows,list) or len(rows)>self.max_messages:
            raise ValueError("Invalid stored history")
        for i,row in enumerate(rows):
            if not isinstance(row,dict) or set(row)!={"role","content"} or row["role"]!=("user" if i%2==0 else "assistant"):
                raise ValueError("Invalid stored history")
            _message(row["content"])
        return rows

    def _encode(self,rows):
        return document_bytes(rows,maximum=self.max_bytes).decode("utf-8")

    def _load(self,session,owner,identity):
        row=session.scalar(select(WebConversation).where(WebConversation.id==_identity(identity),
                            WebConversation.owner==_owner(owner)))
        if row is None:raise LookupError("Conversation unavailable")
        return row

    def create(self,owner):
        identity=secrets.token_hex(16)
        with self.queue.db.transaction() as session:
            session.add(WebConversation(id=identity,owner=_owner(owner),revision=0,history="[]"))
        return identity

    def get(self,owner,identity):
        with self.queue.db.transaction() as session:
            row=self._load(session,owner,identity)
            return Conversation(row.id,row.revision,row.pending is not None,tuple(self._decode(row.history)))

    def list(self,owner,*,limit=20,after=None):
        """Return owner-scoped metadata in identity order, never history or tokens."""
        owner=_owner(owner)
        if type(limit) is not int or not 1<=limit<=100:
            raise ValueError("Invalid conversation page size")
        stmt=select(WebConversation.id,WebConversation.revision,
                    WebConversation.pending.is_not(None).label("pending")).where(WebConversation.owner==owner)
        if after is not None:stmt=stmt.where(WebConversation.id>_identity(after))
        with self.queue.db.transaction() as session:
            rows=session.execute(stmt.order_by(WebConversation.id).limit(limit+1)).all()
        more=len(rows)>limit
        rows=rows[:limit]
        return {"data":[{"id":row.id,"revision":row.revision,"pending":bool(row.pending)} for row in rows],
                "next_cursor":rows[-1].id if more else None}

    def delete(self,owner,identity,*,revision):
        """Delete a matching revision, including pending sessions.

        Running generators may finish; their conditional update cannot recreate
        the removed row. Queue metadata retains its normal retention policy.
        """
        owner,identity=_owner(owner),_identity(identity)
        if type(revision) is not int or not 0<=revision<2**31:
            raise ValueError("Invalid revision")
        with self.queue.db.transaction() as session:
            result=session.execute(delete(WebConversation).where(
                WebConversation.owner==owner,WebConversation.id==identity,
                WebConversation.revision==revision))
            if result.rowcount==1:return True
            self._load(session,owner,identity)
            raise ConversationConflict("Conversation changed")

    def inventory(self,owner,identities):
        owner=_owner(owner)
        if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100:
            raise ValueError("Invalid session inventory")
        keys=tuple(_identity(i) for i in identities)
        if len(set(keys))!=len(keys):raise ValueError("Duplicate session")
        with self.queue.db.transaction() as session:
            rows=session.execute(select(WebConversation.id,WebConversation.revision,
                WebConversation.pending.is_not(None)).where(WebConversation.owner==owner,
                WebConversation.id.in_(keys))).all()
        found={i:{"id":i,"revision":revision,"pending":bool(pending)} for i,revision,pending in rows}
        return {i:found.get(i) for i in keys}

    def delete_batch(self,owner,changes):
        """All selected revisions must match, including ownership."""
        owner=_owner(owner)
        if not isinstance(changes,dict) or not 1<=len(changes)<=100:
            raise ValueError("Invalid session selection")
        keys=tuple((_identity(i),revision) for i,revision in changes.items())
        if any(type(revision) is not int or not 0<=revision<2**31 for _,revision in keys):
            raise ValueError("Invalid revision")
        with self.queue.db.transaction() as session:
            stmt=delete(WebConversation).where(WebConversation.owner==owner,
                tuple_(WebConversation.id,WebConversation.revision).in_(keys))
            if session.execute(stmt.execution_options(synchronize_session=False)).rowcount!=len(keys):
                raise ConversationConflict("Conversation selection changed")
        return len(keys)

    def submit(self,owner,identity,text,*,revision):
        text=_message(text)
        if type(revision) is not int or not 0<=revision<2**31-2:
            raise ValueError("Invalid revision")
        if not self.queue.registered(self.job_name):
            raise RuntimeError("Reply handler unavailable")
        with self.queue.db.transaction() as session:
            row=self._load(session,owner,identity)
            if row.revision!=revision or row.pending is not None:
                raise ConversationConflict("Conversation changed")
            history=self._decode(row.history)
            if len(history)+2>self.max_messages or len(history)%2:
                raise ConversationConflict("Conversation is full or incomplete")
            history.append({"role":"user","content":text})
            raw=self._encode(history)
            # Reserve a full assistant response including worst-case JSON escaping.
            if len(raw.encode("utf-8"))+72064>self.max_bytes:
                raise ConversationConflict("Conversation byte budget reached")
            token=secrets.token_hex(16)
            result=session.execute(update(WebConversation).where(WebConversation.id==identity,
                WebConversation.owner==owner,WebConversation.revision==revision,WebConversation.pending.is_(None))
                .values(history=raw,revision=revision+1,pending=token))
            if result.rowcount!=1:raise ConversationConflict("Conversation changed")
            self.queue.dispatch(self.job_name,{"owner":owner,"id":identity,"token":token},session=session)
        return revision+1

    def reply_handler(self,resolve_principal,generate):
        if not callable(resolve_principal) or not callable(generate):
            raise TypeError("Trusted identity and generation callbacks required")
        def handle(payload):
            if not isinstance(payload,dict) or set(payload)!={"owner","id","token"}:
                raise ValueError("Invalid reply job")
            owner,identity,token=_owner(payload["owner"]),_identity(payload["id"]),_identity(payload["token"])
            with self.queue.db.transaction() as session:
                try:row=self._load(session,owner,identity)
                except LookupError:return False
                if row.pending!=token:return False
                rows=self._decode(row.history)
                revision=row.revision
            principal=sync_call(resolve_principal,owner)
            if principal is None:
                # Remove the uncompleted user message without generating a reply.
                rows=rows[:-1]
            else:
                answer=_message(sync_call(generate,principal,tuple(dict(r) for r in rows)))
                rows.append({"role":"assistant","content":answer})
            raw=self._encode(rows)
            with self.queue.db.transaction() as session:
                result=session.execute(update(WebConversation).where(WebConversation.owner==owner,
                    WebConversation.id==identity,WebConversation.pending==token,WebConversation.revision==revision)
                    .values(history=raw,pending=None,revision=revision+1))
                return result.rowcount==1
        return handle

    def cancel(self,owner,identity,*,revision):
        """Invalidate outstanding reply token; a running generator may still finish."""
        with self.queue.db.transaction() as session:
            row=self._load(session,owner,identity)
            if type(revision) is not int or row.revision!=revision or row.pending is None:
                raise ConversationConflict("Conversation changed")
            rows=self._decode(row.history)[:-1]
            result=session.execute(update(WebConversation).where(WebConversation.owner==owner,
                WebConversation.id==identity,WebConversation.revision==revision,WebConversation.pending==row.pending)
                .values(history=self._encode(rows),revision=revision+1,pending=None))
            if result.rowcount!=1:raise ConversationConflict("Conversation changed")
        return revision+1


class MessageInput(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    text:str=Field(min_length=1,max_length=12000)
    revision:int=Field(ge=0,lt=2**31-2)


class RevisionInput(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    revision:int=Field(ge=0,lt=2**31-2)


class SessionSelection(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    identities:list[str]=Field(min_length=1,max_length=100)

class SessionDeletion(BaseModel):
    model_config=ConfigDict(extra="forbid",strict=True)
    revisions:dict[str,int]=Field(min_length=1,max_length=100)


def web_chat_router(service,current_user,owner_for,admit,authorize_mutation):
    if not isinstance(service,WebConversations) or not all(callable(v) for v in (current_user,owner_for,admit,authorize_mutation)):
        raise TypeError("Explicit web chat policies required")
    router=APIRouter(prefix="/converse/web")
    private={"Cache-Control":"private, no-store"}
    def owner(user):
        if user is None:raise HTTPException(401,"Authentication required",headers=private)
        return _owner(sync_call(owner_for,user))
    def allow(request,user):
        identity=owner(user)
        if sync_call(authorize_mutation,request,user) is not True:
            raise HTTPException(403,"Mutation denied",headers=private)
        if sync_call(admit,user) is not True:
            raise HTTPException(429,"Conversation admission denied",headers=private)
        return identity
    def operation(fn):
        try:return fn()
        except LookupError:raise HTTPException(404,"Conversation unavailable",headers=private) from None
        except ConversationConflict:raise HTTPException(409,"Conversation changed",headers=private) from None
        except (ValueError,UnicodeError):raise HTTPException(422,"Invalid conversation",headers=private) from None

    @router.post("/sessions",status_code=201)
    def create(request:Request,response:Response,user=Depends(current_user)):
        response.headers.update(private)
        return {"id":service.create(allow(request,user)),"revision":0}

    @router.get("/sessions")
    def list_sessions(response:Response,limit:int=20,after:str|None=None,user=Depends(current_user)):
        response.headers.update(private)
        return operation(lambda:service.list(owner(user),limit=limit,after=after))

    @router.delete("/sessions/{identity}",status_code=204)
    def delete_session(identity:str,revision:int,request:Request,user=Depends(current_user)):
        operation(lambda:service.delete(allow(request,user),identity,revision=revision))
        return Response(status_code=204,headers=private)

    @router.post("/sessions/inventory")
    def inventory(data:SessionSelection,response:Response,user=Depends(current_user)):
        response.headers.update(private)
        return operation(lambda:service.inventory(owner(user),data.identities))

    @router.post("/sessions/delete-batch")
    def delete_batch(data:SessionDeletion,request:Request,response:Response,user=Depends(current_user)):
        response.headers.update(private)
        who=allow(request,user)
        return {"deleted":operation(lambda:service.delete_batch(who,data.revisions))}

    @router.get("/sessions/{identity}")
    def get(identity:str,response:Response,user=Depends(current_user)):
        response.headers.update(private)
        row=operation(lambda:service.get(owner(user),identity))
        return {"id":row.id,"revision":row.revision,"pending":row.pending,"messages":row.messages}

    @router.post("/sessions/{identity}/messages",status_code=202)
    def submit(identity:str,data:MessageInput,request:Request,response:Response,user=Depends(current_user)):
        response.headers.update(private)
        who=allow(request,user)
        return {"revision":operation(lambda:service.submit(who,identity,data.text,revision=data.revision))}

    @router.post("/sessions/{identity}/cancel")
    def cancel(identity:str,data:RevisionInput,request:Request,response:Response,user=Depends(current_user)):
        response.headers.update(private)
        who=allow(request,user)
        return {"revision":operation(lambda:service.cancel(who,identity,revision=data.revision))}
    return router
