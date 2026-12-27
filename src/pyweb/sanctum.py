"""Explicit scoped bearer delegation, separate from unrestricted auth tokens."""
import json
import re
import secrets
import time
from itertools import islice
from sqlalchemy import String, Text, BigInteger, ForeignKey, select, delete, or_
from sqlalchemy.orm import Mapped, mapped_column
from fastapi import HTTPException, Request
from .auth import Token, User
from .database import Model
from .security import digest

class ScopedToken(Model):
    __tablename__ = "pyweb_scoped_tokens"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    digest: Mapped[str] = mapped_column(String(64), unique=True)
    parent: Mapped[str] = mapped_column(ForeignKey("auth_tokens.digest", ondelete="CASCADE"), index=True)
    abilities: Mapped[str] = mapped_column(Text)
    expires: Mapped[int] = mapped_column(BigInteger, index=True)
    __hidden__ = ("digest", "parent", "abilities")

def _ability(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9:_-]{0,79}", name):
        raise ValueError("Invalid ability")
    return name

def _ability_set(values):
    from collections.abc import Mapping
    if isinstance(values,(str,bytes,Mapping)):
        raise ValueError("Expected ability inventory")
    try:
        rows=tuple(islice(iter(values),101))
    except TypeError:
        raise ValueError("Expected ability inventory") from None
    if not 1<=len(rows)<=100:
        raise ValueError("Invalid ability inventory")
    names=tuple(_ability(name) for name in rows)
    if len(set(names))!=len(names):raise ValueError('Duplicate ability')
    return frozenset(names)


def _stored_abilities(raw,allowed):
    if not isinstance(raw,str) or len(raw)>16384:
        return frozenset()
    try:
        values=json.loads(raw)
        if not isinstance(values,list):
            return frozenset()
        return _ability_set(values)&allowed
    except (ValueError,TypeError,RecursionError):
        return frozenset()


class ScopedTokens:
    def __init__(self, db, allowed):
        self.db = db
        self.allowed = _ability_set(allowed)
        if not 1 <= len(self.allowed) <= 100:
            raise ValueError("Invalid ability catalog")

    def issue(self, owner, parent_token, abilities, *, ttl=3600):
        if type(owner) is not int or not 1<=owner<2**63:
            raise PermissionError("Invalid owner")
        if not isinstance(parent_token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}", parent_token):
            raise PermissionError("Invalid parent credential")
        if type(ttl) is not int or not 1 <= ttl <= 86400:
            raise ValueError("Invalid token lifetime")
        values = _ability_set(abilities)
        if not values or not values <= self.allowed:
            raise PermissionError("Ability not allowed")
        now = int(time.time())
        raw = "pat_" + secrets.token_urlsafe(32)
        identity = secrets.token_hex(16)
        with self.db.transaction() as session:
            parent = session.get(Token, digest(parent_token))
            if parent is None or parent.user_id != owner or parent.expires <= now:
                raise PermissionError("Invalid parent credential")
            session.add(ScopedToken(id=identity, digest=digest(raw), parent=parent.digest,
                abilities=json.dumps(sorted(values)), expires=min(now+ttl,parent.expires)))
        return {"id": identity, "token": raw}

    def rotate(self,owner,parent_token,identity,abilities,*,ttl=3600):
        """Replace a live token under its original parent, without widening
        its authority or extending its original expiration.
        """
        if type(owner) is not int or not 1<=owner<2**63:
            raise PermissionError("Invalid owner")
        if not isinstance(parent_token,str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}",parent_token):
            raise PermissionError("Invalid parent credential")
        if not isinstance(identity,str) or not re.fullmatch(r"[a-f0-9]{32}",identity):
            raise ValueError("Invalid token identity")
        if type(ttl) is not int or not 1<=ttl<=86400:
            raise ValueError("Invalid token lifetime")
        requested=_ability_set(abilities)
        parent_digest=digest(parent_token)
        now=int(time.time())
        with self.db.transaction() as session:
            parent=session.get(Token,parent_digest)
            old=session.get(ScopedToken,identity)
            if (parent is None or parent.user_id!=owner or parent.expires<=now
                    or old is None or old.parent!=parent_digest or old.expires<=now):
                raise PermissionError("Token unavailable")
            if not requested<=_stored_abilities(old.abilities,self.allowed):
                raise PermissionError("Ability not allowed")
            expires=min(old.expires,parent.expires,now+ttl)
            raw="pat_"+secrets.token_urlsafe(32)
            new_id=secrets.token_hex(16)
            # Guard against another rotation or revocation of the selected row.
            removed=session.execute(delete(ScopedToken).where(
                ScopedToken.id==identity,ScopedToken.parent==parent_digest,
                ScopedToken.expires==old.expires,ScopedToken.abilities==old.abilities))
            if removed.rowcount!=1:
                raise PermissionError("Token unavailable")
            session.add(ScopedToken(id=new_id,digest=digest(raw),parent=parent_digest,
                abilities=json.dumps(sorted(requested)),expires=expires))
        return {"id":new_id,"token":raw}

    def revoke(self, owner, identity):
        if type(owner) is not int or not 1<=owner<2**63:
            raise ValueError("Invalid owner")
        if not isinstance(identity, str) or not re.fullmatch(r"[a-f0-9]{32}", identity):
            raise ValueError("Invalid token identity")
        with self.db.transaction() as session:
            return session.execute(delete(ScopedToken).where(ScopedToken.id == identity,
                ScopedToken.parent.in_(select(Token.digest).where(Token.user_id == owner)))).rowcount == 1

    def listing(self, owner, *, after="", limit=20):
        if type(owner) is not int or not 1<=owner<2**63 or type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Invalid token listing")
        if not isinstance(after,str) or (after and not re.fullmatch(r"[a-f0-9]{32}",after)):
            raise ValueError("Invalid cursor")
        now = int(time.time())
        with self.db.transaction() as session:
            rows = session.execute(select(ScopedToken, Token)
                .join(Token, ScopedToken.parent == Token.digest)
                .where(Token.user_id == owner, ScopedToken.id > after,
                       ScopedToken.expires > now, Token.expires > now)
                .order_by(ScopedToken.id).limit(limit + 1)).all()
            data = [{"id": scoped.id, "abilities": sorted(_stored_abilities(scoped.abilities,self.allowed)),
                     "expires": min(scoped.expires, parent.expires)}
                    for scoped, parent in rows[:limit]]
        return {"data": data, "next_after": data[-1]["id"] if len(rows) > limit else None}

    def prune(self):
        now = int(time.time())
        with self.db.transaction() as session:
            return session.execute(delete(ScopedToken).where(or_(
                ScopedToken.expires <= now,
                ~ScopedToken.parent.in_(select(Token.digest).where(Token.expires > now))
            ))).rowcount

    def require(self, *required):
        return self._guard(required,mode="all")

    def require_any(self,*required):
        """Require at least one explicitly configured token ability."""
        return self._guard(required,mode="any")

    def _guard(self,required,*,mode):
        needs = _ability_set(required)
        if not needs or not needs <= self.allowed:
            raise ValueError("Explicit known abilities required")
        def dependency(request: Request):
            headers = request.headers.getlist("authorization")
            match = re.fullmatch(r"(?i:Bearer) (pat_[A-Za-z0-9_-]{43})", headers[0]) if len(headers) == 1 else None
            if match is None:
                raise HTTPException(401,"Scoped token required", headers={"WWW-Authenticate":"Bearer"})
            now = int(time.time())
            with self.db.transaction() as session:
                result = session.execute(select(ScopedToken, Token, User)
                    .join(Token, ScopedToken.parent == Token.digest).join(User, Token.user_id == User.id)
                    .where(ScopedToken.digest == digest(match[1]), ScopedToken.expires > now,
                           Token.expires > now)).first()
                if result is None:
                    raise HTTPException(401,"Invalid scoped token", headers={"WWW-Authenticate":"Bearer"})
                scoped, parent, user = result
                granted=_stored_abilities(scoped.abilities,self.allowed)
                if not (needs<=granted if mode=="all" else bool(needs&granted)):
                    raise HTTPException(403,"Missing token ability")
                return {"id":user.id, "email":user.email}
        return dependency


    def revoke_many(self,owner,identities,*,confirmed=False):
        """Revoke all selected owner tokens, or none if any is unavailable."""
        if type(owner) is not int or not 1<=owner<2**63:
            raise ValueError("Invalid owner")
        if confirmed is not True:
            raise PermissionError("Revocation confirmation required")
        if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100:
            raise ValueError("Invalid token inventory")
        ids=tuple(identities)
        if any(not isinstance(v,str) or not re.fullmatch(r"[a-f0-9]{32}",v) for v in ids) or len(set(ids))!=len(ids):
            raise ValueError("Invalid token identities")
        class Conflict(Exception):pass
        try:
            with self.db.transaction() as session:
                result=session.execute(delete(ScopedToken).where(
                    ScopedToken.id.in_(ids),
                    ScopedToken.parent.in_(select(Token.digest).where(Token.user_id==owner))))
                if result.rowcount!=len(ids):
                    raise Conflict()
            return True
        except Conflict:
            return False

    def token_status(self,owner,identities):
        """Owner-only status without returning credential material."""
        if type(owner) is not int or not 1<=owner<2**63:
            raise ValueError("Invalid owner")
        if not isinstance(identities,(tuple,list)) or not 1<=len(identities)<=100:
            raise ValueError("Invalid token inventory")
        ids=tuple(identities)
        if any(not isinstance(v,str) or not re.fullmatch(r"[a-f0-9]{32}",v) for v in ids) or len(set(ids))!=len(ids):
            raise ValueError("Invalid token identities")
        now=int(time.time())
        with self.db.transaction() as session:
            rows=session.execute(select(ScopedToken,Token)
                .join(Token,ScopedToken.parent==Token.digest)
                .where(Token.user_id==owner,ScopedToken.id.in_(ids))).all()
            result={}
            for scoped,parent in rows:
                expires=min(scoped.expires,parent.expires)
                abilities=sorted(_stored_abilities(scoped.abilities,self.allowed))
                result[scoped.id]={"id":scoped.id,"active":expires>now and bool(abilities),
                                   "expires":expires,"abilities":abilities}
        return {identity:result[identity] for identity in ids if identity in result}
