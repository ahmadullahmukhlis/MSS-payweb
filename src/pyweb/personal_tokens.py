"""Standalone scoped personal credentials; no fallback to unrestricted auth."""
import re,secrets,time,json
from sqlalchemy import String,Text,BigInteger,ForeignKey,select,delete,update
from sqlalchemy.orm import Mapped,mapped_column
from fastapi import Request,HTTPException
from .database import Model
from .auth import User
from .sanctum import _ability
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
class PersonalTokens:
    def __init__(self,db,allowed,authorize):
        self.db,self.allowed,self.authorize=db,frozenset(_ability(a) for a in allowed),authorize
        if not 1<=len(self.allowed)<=100 or not callable(authorize):raise ValueError("Explicit policy required")
    def issue(self,user,name,abilities,*,ttl=86400):
        if not isinstance(name,str) or not 1<=len(name)<=80 or any(ord(c)<32 for c in name) or type(ttl) is not int or not 1<=ttl<=365*86400:raise ValueError("Invalid token options")
        granted=frozenset(_ability(a) for a in abilities)
        if not granted or not granted<=self.allowed or self.authorize(user,"issue",granted) is not True:raise PermissionError("Issuance denied")
        raw="personal_"+secrets.token_urlsafe(32);identity=secrets.token_hex(16)
        with self.db.transaction() as s:
            if s.get(User,user["id"]) is None:raise PermissionError("Unknown owner")
            s.add(PersonalToken(id=identity,digest=digest(raw),owner=user["id"],name=name,abilities=json.dumps(sorted(granted)),expires=int(time.time())+ttl))
        return {"id":identity,"token":raw}
    def listing(self,user,*,after="",limit=20):
        if (after and not re.fullmatch(r"[a-f0-9]{32}",after)) or type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid cursor")
        if self.authorize(user,"list",frozenset()) is not True:raise PermissionError("Listing denied")
        with self.db.transaction() as s:
            rows=list(s.scalars(select(PersonalToken).where(PersonalToken.owner==user["id"],PersonalToken.id>after).order_by(PersonalToken.id).limit(limit+1)))
            data=[{"id":r.id,"name":r.name,"abilities":sorted(set(json.loads(r.abilities))&self.allowed),"expires":r.expires,"last_used":r.last_used} for r in rows[:limit]]
        return {"data":data,"next_after":data[-1]["id"] if len(rows)>limit else None}
    def revoke(self,user,identity):
        if not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):raise ValueError("Invalid ID")
        if self.authorize(user,"revoke",frozenset()) is not True:raise PermissionError("Revocation denied")
        with self.db.transaction() as s:return s.execute(delete(PersonalToken).where(PersonalToken.id==identity,PersonalToken.owner==user["id"])).rowcount==1
    def require(self,*abilities):
        wanted=frozenset(_ability(a) for a in abilities)
        if not wanted or not wanted<=self.allowed:raise ValueError("Explicit abilities required")
        def dependency(request:Request):
            headers=request.headers.getlist("authorization")
            match=re.fullmatch(r"(?i:Bearer) (personal_[A-Za-z0-9_-]{43})",headers[0]) if len(headers)==1 else None
            if not match:raise HTTPException(401,"Personal token required")
            now=int(time.time())
            with self.db.transaction() as s:
                result=s.execute(select(PersonalToken,User).join(User,PersonalToken.owner==User.id).where(PersonalToken.digest==digest(match[1]),PersonalToken.expires>now)).first()
                if result is None:raise HTTPException(401,"Invalid token")
                token,user=result;principal={"id":user.id,"email":user.email}
                try:values=json.loads(token.abilities)
                except (ValueError,TypeError,RecursionError):raise HTTPException(403,"Ability denied") from None
                if not isinstance(values,list) or any(not isinstance(v,str) for v in values):
                    raise HTTPException(403,"Ability denied")
                if not wanted<=set(values)&self.allowed or self.authorize(principal,"use",wanted) is not True:raise HTTPException(403,"Ability denied")
                changed=s.execute(update(PersonalToken).where(PersonalToken.id==token.id,PersonalToken.digest==digest(match[1]),PersonalToken.expires>int(time.time()),PersonalToken.abilities==token.abilities).values(last_used=now)).rowcount
                if changed!=1:raise HTTPException(401,"Invalid token")
                return principal
        return dependency
    def prune(self):
        with self.db.transaction() as s:return s.execute(delete(PersonalToken).where(PersonalToken.expires<=int(time.time()))).rowcount
