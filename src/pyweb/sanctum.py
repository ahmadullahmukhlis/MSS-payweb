"""Explicit scoped bearer delegation, separate from unrestricted auth tokens."""
import json
import re
import secrets
import time
from sqlalchemy import String, Text, BigInteger, ForeignKey, select, delete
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
    __hidden__ = ("parent", "abilities")

def _ability(name):
    if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9:_-]{0,79}", name):
        raise ValueError("Invalid ability")
    return name

class ScopedTokens:
    def __init__(self, db, allowed):
        self.db = db
        self.allowed = frozenset(_ability(name) for name in allowed)
        if not 1 <= len(self.allowed) <= 100:
            raise ValueError("Invalid ability catalog")

    def issue(self, owner, parent_token, abilities, *, ttl=3600):
        if not isinstance(parent_token, str) or not re.fullmatch(r"[A-Za-z0-9_-]{43}", parent_token):
            raise PermissionError("Invalid parent credential")
        if type(ttl) is not int or not 1 <= ttl <= 86400:
            raise ValueError("Invalid token lifetime")
        values = frozenset(_ability(name) for name in abilities)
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

    def revoke(self, owner, identity):
        if not isinstance(identity, str) or not re.fullmatch(r"[a-f0-9]{32}", identity):
            raise ValueError("Invalid token identity")
        with self.db.transaction() as session:
            return session.execute(delete(ScopedToken).where(ScopedToken.id == identity,
                ScopedToken.parent.in_(select(Token.digest).where(Token.user_id == owner)))).rowcount == 1

    def require(self, *required):
        needs = frozenset(_ability(name) for name in required)
        if not needs or not needs <= self.allowed:
            raise ValueError("Explicit known abilities required")
        def dependency(request: Request):
            headers = request.headers.getlist("authorization")
            match = re.fullmatch(r"Bearer (pat_[A-Za-z0-9_-]{43})", headers[0], re.I) if len(headers) == 1 else None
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
                if not needs <= set(json.loads(scoped.abilities)):
                    raise HTTPException(403,"Missing token ability")
                return {"id":user.id, "email":user.email}
        return dependency
