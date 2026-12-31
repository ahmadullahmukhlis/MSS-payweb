"""Standalone scoped personal credentials; no fallback to unrestricted auth."""
import re,secrets,time,json
from sqlalchemy import String,Text,BigInteger,ForeignKey,select,delete,update
from sqlalchemy.orm import Mapped,mapped_column
from fastapi import Request,HTTPException
from .database import Model
from .auth import User
from .accounts import _mutation_count
from .sanctum import _ability_set, _stored_abilities
from .orm_tools import sync_call
from .security import digest
class PersonalToken(Model):
    __tablename__="pyweb_personal_tokens"
    id:Mapped[str]=mapped_column(String(32),primary_key=True)
    digest:Mapped[str]=mapped_column(String(64),unique=True)
    owner:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    name:Mapped[str]=mapped_column(String(80))
    abilities:Mapped[str]=mapped_column(Text)
    expires:Mapped[int]=mapped_column(BigInteger,index=True)
    last_used:Mapped[int|None]=mapped_column(BigInteger,nullable=True)
    __hidden__=("digest",)
def _owner(user):
    identity=user.get("id") if isinstance(user,dict) else None
    if type(identity) is not int or not 1<=identity<2**63:
        raise PermissionError("Invalid owner")
    return identity

class PersonalTokens:
    def __init__(self,db,allowed,authorize):
        self.db,self.allowed,self.authorize=db,_ability_set(allowed),authorize
        if not 1<=len(self.allowed)<=100 or not callable(authorize):raise ValueError("Explicit policy required")
    def issue(self,user,name,abilities,*,ttl=86400):
        uid=_owner(user)
        if not isinstance(name,str) or not 1<=len(name)<=80 or not name.strip() or any(ord(c)<32 or ord(c)==127 for c in name) or type(ttl) is not int or not 1<=ttl<=365*86400:raise ValueError("Invalid token options")
        granted=_ability_set(abilities)
        if not granted<=self.allowed or sync_call(self.authorize,user,"issue",granted) is not True:raise PermissionError("Issuance denied")
        raw="personal_"+secrets.token_urlsafe(32);identity=secrets.token_hex(16)
        with self.db.transaction() as s:
            if s.scalar(select(User.id).where(User.id==uid).with_for_update()) is None:raise PermissionError("Unknown owner")
            s.add(PersonalToken(id=identity,digest=digest(raw),owner=uid,name=name,abilities=json.dumps(sorted(granted)),expires=int(time.time())+ttl))
        return {"id":identity,"token":raw}
    def listing(self,user,*,after="",limit=20):
        uid=_owner(user)
        if not isinstance(after,str) or (after and not re.fullmatch(r"[a-f0-9]{32}",after)) or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid cursor")
        if sync_call(self.authorize,user,"list",frozenset()) is not True:raise PermissionError("Listing denied")
        with self.db.transaction() as s:
            rows=list(s.scalars(select(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id>after).order_by(PersonalToken.id).limit(limit+1)))
            data=[{"id":r.id,"name":r.name,"abilities":sorted(_stored_abilities(r.abilities,self.allowed)),"expires":r.expires,"last_used":r.last_used} for r in rows[:limit]]
        return {"data":data,"next_after":data[-1]["id"] if len(rows)>limit else None}
    def revoke(self,user,identity):
        uid=_owner(user)
        if not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):raise ValueError("Invalid ID")
        if sync_call(self.authorize,user,"revoke",frozenset()) is not True:raise PermissionError("Revocation denied")
        with self.db.transaction() as s:return _mutation_count(s, delete(PersonalToken).where(PersonalToken.id==identity,PersonalToken.owner==uid))==1
    def revoke_selected(self,user,identities,*,confirmed=False):
        uid=_owner(user)
        if confirmed is not True:
            raise PermissionError("Confirmation required")
        if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100:
            raise ValueError("Invalid token selection")
        ids=tuple(identities)
        if any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in ids) or len(set(ids))!=len(ids):
            raise ValueError("Invalid token identities")
        if sync_call(self.authorize,user,"revoke",frozenset()) is not True:
            raise PermissionError("Revocation denied")
        class SelectionConflict(Exception):pass
        try:
            with self.db.transaction() as s:
                count=_mutation_count(s, delete(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id.in_(ids)))
                if count!=len(ids):raise SelectionConflict()
            return True
        except SelectionConflict:
            return False

    def reduce_abilities(self,user,identity,abilities):
        """Narrow a live credential without issuing or exposing its secret."""
        uid=_owner(user)
        if not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):
            raise ValueError("Invalid ID")
        requested=_ability_set(abilities)
        if not requested<=self.allowed or sync_call(self.authorize,user,"reduce",requested) is not True:
            raise PermissionError("Ability reduction denied")
        now=int(time.time())
        with self.db.transaction() as s:
            token=s.scalar(select(PersonalToken).where(PersonalToken.id==identity,PersonalToken.owner==uid,PersonalToken.expires>now))
            if token is None:return False
            granted=_stored_abilities(token.abilities,self.allowed)
            if not requested<=granted:
                raise PermissionError("Cannot expand token abilities")
            return _mutation_count(s, update(PersonalToken).where(PersonalToken.id==identity,PersonalToken.owner==uid,PersonalToken.abilities==token.abilities,PersonalToken.expires>int(time.time())).values(abilities=json.dumps(sorted(requested))))==1

    def shorten_lifetime(self,user,identity,*,ttl):
        uid=_owner(user)
        if not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):raise ValueError("Invalid ID")
        if type(ttl) is not int or not 1<=ttl<=365*86400:raise ValueError("Invalid lifetime")
        if sync_call(self.authorize,user,"shorten",frozenset()) is not True:raise PermissionError("Lifetime change denied")
        now=int(time.time());expires=now+ttl
        with self.db.transaction() as s:
            return _mutation_count(s, update(PersonalToken).where(PersonalToken.id==identity,PersonalToken.owner==uid,PersonalToken.expires>expires).values(expires=expires))==1

    def require(self,*abilities):
        return self._guard(abilities,mode="all")
    def require_any(self,*abilities):
        return self._guard(abilities,mode="any")
    def _guard(self,abilities,*,mode):
        wanted=_ability_set(abilities)
        if not wanted<=self.allowed:raise ValueError("Explicit abilities required")
        def dependency(request:Request):
            headers=request.headers.getlist("authorization")
            match=re.fullmatch(r"(?i:Bearer) (personal_[A-Za-z0-9_-]{43})",headers[0]) if len(headers)==1 else None
            if not match:raise HTTPException(401,"Personal token required",headers={"WWW-Authenticate":"Bearer"})
            now=int(time.time())
            with self.db.transaction() as s:
                result=s.execute(select(PersonalToken,User).join(User,PersonalToken.owner==User.id).where(PersonalToken.digest==digest(match[1]),PersonalToken.expires>now)).first()
                if result is None:raise HTTPException(401,"Invalid token",headers={"WWW-Authenticate":"Bearer"})
                token,user=result;principal={"id":user.id,"email":user.email}
                granted=_stored_abilities(token.abilities,self.allowed)
                if mode=="all":
                    permitted=wanted<=granted and sync_call(self.authorize,principal,"use",wanted) is True
                else:
                    permitted=any(sync_call(self.authorize,principal,"use",frozenset({ability})) is True
                                  for ability in sorted(wanted&granted))
                if not permitted:raise HTTPException(403,"Ability denied")
                changed=_mutation_count(s, update(PersonalToken).where(PersonalToken.id==token.id,PersonalToken.digest==digest(match[1]),PersonalToken.expires>int(time.time()),PersonalToken.abilities==token.abilities).values(last_used=now))
                if changed!=1:raise HTTPException(401,"Invalid token")
                return principal
        return dependency
    def selected_status(self,user,identities):
        uid=_owner(user)
        if not isinstance(identities,(list,tuple)) or not 1<=len(identities)<=100 or any(not isinstance(i,str) or not re.fullmatch(r"[a-f0-9]{32}",i) for i in identities) or len(set(identities))!=len(identities):
            raise ValueError("Invalid token selection")
        if sync_call(self.authorize,user,"list",frozenset()) is not True:raise PermissionError("Listing denied")
        now=int(time.time())
        with self.db.transaction() as s:
            rows=s.scalars(select(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id.in_(identities)))
            found={}
            for row in rows:
                abilities=sorted(_stored_abilities(row.abilities,self.allowed))
                found[row.id]={"id":row.id,"name":row.name,"active":row.expires>now and bool(abilities),"expires":row.expires,"abilities":abilities,"last_used":row.last_used}
        return {i:found.get(i) for i in identities}

    def expiring(self,user,*,within=3600,limit=100):
        uid=_owner(user)
        if type(within) is not int or not 1<=within<=365*86400 or type(limit) is not int or not 1<=limit<=100:
            raise ValueError("Invalid expiry selection")
        if sync_call(self.authorize,user,"list",frozenset()) is not True:
            raise PermissionError("Listing denied")
        now=int(time.time())
        with self.db.transaction() as s:
            rows=s.scalars(select(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.expires>now,PersonalToken.expires<=now+within).order_by(PersonalToken.expires,PersonalToken.id).limit(limit))
            return tuple({"id":row.id,"name":row.name,"expires":row.expires,"remaining":row.expires-now} for row in rows)

    def rename(self,user,identity,name):
        uid=_owner(user)
        if not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):
            raise ValueError("Invalid token ID")
        if not isinstance(name,str) or not 1<=len(name)<=80 or not name.strip() or any(ord(c)<32 or ord(c)==127 for c in name):
            raise ValueError("Invalid token name")
        if sync_call(self.authorize,user,"rename",frozenset()) is not True:
            raise PermissionError("Rename denied")
        with self.db.transaction() as s:
            return _mutation_count(s, update(PersonalToken).where(PersonalToken.owner==uid,PersonalToken.id==identity).values(name=name))==1

    def inventory(self,user):
        from sqlalchemy import func,case
        uid=_owner(user)
        if sync_call(self.authorize,user,"list",frozenset()) is not True:
            raise PermissionError("Listing denied")
        now=int(time.time())
        with self.db.transaction() as s:
            total,active,unused=s.execute(select(func.count(),func.coalesce(func.sum(case((PersonalToken.expires>now,1),else_=0)),0),func.coalesce(func.sum(case((PersonalToken.last_used.is_(None),1),else_=0)),0)).select_from(PersonalToken).where(PersonalToken.owner==uid)).one()
        return {"total":total,"active":active,"expired":total-active,"unused":unused}

    def prune_batch(self,*,limit=500):
        if type(limit) is not int or not 1<=limit<=1000:
            raise ValueError("Invalid prune limit")
        now=int(time.time())
        with self.db.transaction() as s:
            ids=select(PersonalToken.id).where(PersonalToken.expires<=now).order_by(PersonalToken.expires,PersonalToken.id).limit(limit)
            return _mutation_count(s, delete(PersonalToken).where(PersonalToken.id.in_(ids),PersonalToken.expires<=now))

    def prune(self):
        with self.db.transaction() as s:return _mutation_count(s, delete(PersonalToken).where(PersonalToken.expires<=int(time.time())))
