"""Owner-scoped personal access token lifecycle for Sanctum-style clients."""
import json
import re
import secrets
import time
from typing import Annotated, Literal
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, update, delete, func
from .personal_tokens import PersonalToken, PersonalTokens
from .sanctum import _stored_abilities, _ability
from .security import digest
from .orm_tools import sync_call
from .fortify import AccountRoute

TokenId = Annotated[str, Path(pattern=r"^[a-f0-9]{32}$")]
IdField = Annotated[str, Field(pattern=r"^[a-f0-9]{32}$")]
Ability = Annotated[str, Field(pattern=r"^[a-z][a-z0-9:_-]{0,79}$")]

class Payload(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

class Ids(Payload):
    identities: list[IdField] = Field(min_length=1, max_length=100)

class ConfirmedIds(Ids):
    confirmed: Literal[True]

class Rename(Payload):
    name: str = Field(min_length=1,max_length=80)

class Rotation(Payload):
    abilities: list[Ability] = Field(min_length=1,max_length=100)
    ttl: int = Field(default=86400,ge=1,le=31536000)

class Narrow(Payload):
    abilities: list[Ability] = Field(min_length=1,max_length=100)

class Confirmation(Payload):
    confirmed: Literal[True]

class Conflict(Exception):
    pass

def personal_token_lifecycle_router(service, current_user, recent_user):
    if not isinstance(service, PersonalTokens) or not all(callable(v) for v in (current_user,recent_user)):
        raise TypeError("Token service, authentication and recent authentication required")
    router=APIRouter(prefix="/account/personal-token-lifecycle",route_class=AccountRoute)
    safe={"Cache-Control":"private, no-store"}

    def permit(user, action, abilities=frozenset()):
        uid=user.get("id") if isinstance(user,dict) else None
        if type(uid) is not int or not 1<=uid<2**63:
            raise HTTPException(401,"Authentication required",headers=safe)
        if sync_call(service.authorize,user,action,abilities) is not True:
            raise HTTPException(403,"Token operation denied",headers=safe)
        return uid

    def public(row, now):
        abilities=sorted(_stored_abilities(row.abilities,service.allowed))
        return {"id":row.id,"name":row.name,"abilities":abilities,"expires":row.expires,
                "last_used":row.last_used,"active":row.expires>now and bool(abilities)}

    def owned(session,uid,identity):
        row=session.scalar(select(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id==identity))
        if row is None:
            raise HTTPException(404,"Token unavailable",headers=safe)
        return row

    def selected(values):
        if len(set(values))!=len(values):
            raise HTTPException(422,"Duplicate selection",headers=safe)
        return values

    def change_abilities(user,identity,values,ttl=None):
        wanted=frozenset(selected(values))
        uid=permit(user,"revoke")
        permit(user,"issue",wanted)
        now=int(time.time())
        with service.db.transaction() as s:
            old=owned(s,uid,identity)
            if old.expires<=now or not wanted<=_stored_abilities(old.abilities,service.allowed):
                raise HTTPException(403,"Token authority cannot be expanded",headers=safe)
            where=(PersonalToken.owner==uid,PersonalToken.id==identity,PersonalToken.digest==old.digest,
                   PersonalToken.abilities==old.abilities,PersonalToken.expires==old.expires,
                   PersonalToken.expires>now)
            if ttl is None:
                count=s.execute(update(PersonalToken).where(*where).values(abilities=json.dumps(sorted(wanted)))).rowcount
                if count!=1:raise HTTPException(409,"Token changed",headers=safe)
                return {"id":identity,"abilities":sorted(wanted)}
            raw="personal_"+secrets.token_urlsafe(32)
            new_id=secrets.token_hex(16)
            expires=min(old.expires,now+ttl)
            name=old.name
            if s.execute(delete(PersonalToken).where(*where)).rowcount!=1:
                raise HTTPException(409,"Token changed",headers=safe)
            s.add(PersonalToken(id=new_id,digest=digest(raw),owner=uid,name=name,
                                abilities=json.dumps(sorted(wanted)),expires=expires))
            return {"id":new_id,"token":raw,"expires":expires}

    @router.get("/inventory")
    def inventory(response:Response, state:Literal["all","active","expired"]="all",
                  usage:Literal["all","used","unused"]="all", after:str=Query("",pattern=r"^(?:[a-f0-9]{32})?$"),
                  limit:int=Query(20,ge=1,le=100),user=Depends(current_user)):
        uid=permit(user,"list");response.headers.update(safe);now=int(time.time())
        stmt=select(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id>after)
        if state=="active":stmt=stmt.where(PersonalToken.expires>now)
        if state=="expired":stmt=stmt.where(PersonalToken.expires<=now)
        if usage=="used":stmt=stmt.where(PersonalToken.last_used.is_not(None))
        if usage=="unused":stmt=stmt.where(PersonalToken.last_used.is_(None))
        with service.db.transaction() as s:
            rows=list(s.scalars(stmt.order_by(PersonalToken.id).limit(limit+1)))
            return {"data":[public(row,now) for row in rows[:limit]],"next_after":rows[limit-1].id if len(rows)>limit else None}

    @router.get("/counts")
    def counts(response:Response,user=Depends(current_user)):
        uid=permit(user,"list");response.headers.update(safe);now=int(time.time())
        with service.db.transaction() as s:
            base=select(func.count()).select_from(PersonalToken).where(PersonalToken.owner==uid)
            total=s.scalar(base)
            expired=s.scalar(base.where(PersonalToken.expires<=now))
            unused=s.scalar(base.where(PersonalToken.last_used.is_(None)))
            return {"total":total,"unexpired":total-expired,"expired":expired,"unused":unused,"used":total-unused}

    @router.post("/selection")
    def status(data:Ids,response:Response,user=Depends(current_user)):
        uid=permit(user,"list");response.headers.update(safe);ids=selected(data.identities);now=int(time.time())
        with service.db.transaction() as s:
            rows={r.id:public(r,now) for r in s.scalars(select(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id.in_(ids)))}
            return {"data":[rows[i] for i in ids if i in rows],"unavailable":sum(i not in rows for i in ids)}

    @router.get("/tokens/{identity}")
    def detail(identity:TokenId,response:Response,user=Depends(current_user)):
        uid=permit(user,"list");response.headers.update(safe)
        with service.db.transaction() as s:return public(owned(s,uid,identity),int(time.time()))

    @router.patch("/tokens/{identity}/name")
    def rename(identity:TokenId,data:Rename,response:Response,user=Depends(recent_user)):
        uid=permit(user,"rename");response.headers.update(safe)
        if not data.name.strip() or any(ord(c)<32 or ord(c)==127 for c in data.name):
            raise HTTPException(422,"Invalid token name",headers=safe)
        with service.db.transaction() as s:
            if s.execute(update(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id==identity).values(name=data.name)).rowcount!=1:
                raise HTTPException(404,"Token unavailable",headers=safe)
        return {"id":identity,"name":data.name}

    @router.put("/tokens/{identity}/abilities")
    def narrow(identity:TokenId,data:Narrow,response:Response,user=Depends(recent_user)):
        response.headers.update(safe)
        return change_abilities(user,identity,data.abilities)

    @router.post("/tokens/{identity}/rotate",status_code=201)
    def rotate(identity:TokenId,data:Rotation,response:Response,user=Depends(recent_user)):
        response.headers.update(safe)
        return change_abilities(user,identity,data.abilities,data.ttl)

    @router.post("/revoke-selection")
    def revoke_selection(data:ConfirmedIds,response:Response,user=Depends(recent_user)):
        uid=permit(user,"revoke");response.headers.update(safe);ids=selected(data.identities)
        try:
            with service.db.transaction() as s:
                changed=s.execute(delete(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id.in_(ids))).rowcount
                if changed!=len(ids):raise Conflict()
        except Conflict:
            raise HTTPException(404,"Token selection unavailable",headers=safe) from None
        return {"revoked":changed}

    @router.post("/revoke-expired")
    def revoke_expired(data:Confirmation,response:Response,user=Depends(recent_user)):
        uid=permit(user,"revoke");response.headers.update(safe)
        with service.db.transaction() as s:
            return {"revoked":s.execute(delete(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.expires<=int(time.time()))).rowcount}

    return router
