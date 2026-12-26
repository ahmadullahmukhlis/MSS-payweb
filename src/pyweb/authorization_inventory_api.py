"""Explicitly authorized, bounded Spatie-inspired permission inventory API."""
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select, func, union
from .direct_authorization import DirectAuthorization, UserPermission
from .fortify import AccountRoute
from .authorization import Authorization, Role, Permission, RoleGrant, UserRole
from .auth import User
from .orm_tools import sync_call

Name = Annotated[str, Path(pattern=r"^[a-z][a-z0-9_.:-]{0,99}$")]
Uid = Annotated[int, Path(gt=0, lt=2**63)]
Cursor = Annotated[str, Query(max_length=100, pattern=r"^(?:[a-z][a-z0-9_.:-]{0,99})?$")]
Limit = Annotated[int, Query(ge=1, le=100)]
IdCursor = Annotated[int, Query(ge=0, lt=2**63)]

class Decisions(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    permissions: list[Annotated[str, Field(pattern=r"^[a-z][a-z0-9_.:-]{0,99}$")]] = Field(min_length=1, max_length=100)

def authorization_inventory_router(service, current_user, authorize):
    """authorize(principal, action, target) must explicitly return True."""
    if not isinstance(service, Authorization) or not callable(current_user) or not callable(authorize):
        raise TypeError("Authorization service, identity resolver and explicit policy required")
    router = APIRouter(prefix="/account/authorization", tags=["authorization"],route_class=AccountRoute)
    safe = {"Cache-Control": "private, no-store"}

    def permit(response, user, action, target=None):
        response.headers.update(safe)
        uid = user.get("id") if isinstance(user, dict) else None
        if type(uid) is not int or not 1 <= uid < 2**63:
            raise HTTPException(401, "Authentication required", headers=safe)
        if sync_call(authorize, user, action, target) is not True:
            raise HTTPException(403, "Permission inventory denied", headers=safe)

    def existing(session, model, identity):
        if session.get(model, identity) is None:
            raise HTTPException(404, "Resource unavailable", headers=safe)

    def page(session, stmt, key, after, limit):
        values = list(session.scalars(stmt.where(key > after).order_by(key).limit(limit + 1)))
        return {"data": values[:limit], "next_after": values[limit-1] if len(values) > limit else None}

    @router.get("/roles")
    def roles(response: Response, after: Cursor = "", limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "roles.list")
        with service.db.transaction() as s:
            return page(s, select(Role.name), Role.name, after, limit)

    @router.get("/permissions")
    def permissions(response: Response, after: Cursor = "", limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "permissions.list")
        with service.db.transaction() as s:
            return page(s, select(Permission.name), Permission.name, after, limit)

    @router.get("/roles/{role}/permissions")
    def role_permissions(role: Name, response: Response, after: Cursor = "", limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "roles.permissions", role)
        with service.db.transaction() as s:
            existing(s, Role, role)
            return page(s, select(RoleGrant.permission).where(RoleGrant.role == role), RoleGrant.permission, after, limit)

    @router.get("/permissions/{permission}/roles")
    def permission_roles(permission: Name, response: Response, after: Cursor = "", limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "permissions.roles", permission)
        with service.db.transaction() as s:
            existing(s, Permission, permission)
            return page(s, select(RoleGrant.role).where(RoleGrant.permission == permission), RoleGrant.role, after, limit)

    @router.get("/roles/{role}/users")
    def role_users(role: Name, response: Response, after: IdCursor = 0, limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "roles.users", role)
        with service.db.transaction() as s:
            existing(s, Role, role)
            return page(s, select(UserRole.user_id).where(UserRole.role == role), UserRole.user_id, after, limit)

    @router.get("/permissions/{permission}/users")
    def permission_users(permission: Name, response: Response, after: IdCursor = 0, limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "permissions.users", permission)
        with service.db.transaction() as s:
            existing(s, Permission, permission)
            stmt = select(UserRole.user_id).join(RoleGrant, RoleGrant.role == UserRole.role).where(RoleGrant.permission == permission).distinct()
            if isinstance(service,DirectAuthorization):
                owners=union(stmt,select(UserPermission.user_id).where(UserPermission.permission==permission)).subquery()
                return page(s,select(owners.c.user_id),owners.c.user_id,after,limit)
            return page(s, stmt, UserRole.user_id, after, limit)

    @router.get("/users/{uid}/roles")
    def user_roles(uid: Uid, response: Response, after: Cursor = "", limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "users.roles", uid)
        with service.db.transaction() as s:
            existing(s, User, uid)
            return page(s, select(UserRole.role).where(UserRole.user_id == uid), UserRole.role, after, limit)

    @router.get("/users/{uid}/permissions")
    def user_permissions(uid: Uid, response: Response, after: Cursor = "", limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "users.permissions", uid)
        with service.db.transaction() as s:
            existing(s, User, uid)
            stmt = select(RoleGrant.permission).join(UserRole, UserRole.role == RoleGrant.role).where(UserRole.user_id == uid).distinct()
            if isinstance(service,DirectAuthorization):
                effective=service._effective(uid)
                return page(s,select(effective.c.permission),effective.c.permission,after,limit)
            return page(s, stmt, RoleGrant.permission, after, limit)

    @router.get("/users/{uid}/permissions/{permission}/sources")
    def sources(uid: Uid, permission: Name, response: Response, after: Cursor = "", limit: Limit = 50, user=Depends(current_user)):
        permit(response, user, "users.permission-sources", (uid, permission))
        with service.db.transaction() as s:
            existing(s, User, uid)
            existing(s, Permission, permission)
            stmt = select(UserRole.role).join(RoleGrant, RoleGrant.role == UserRole.role).where(UserRole.user_id == uid, RoleGrant.permission == permission)
            result=page(s, stmt, UserRole.role, after, limit)
            if isinstance(service,DirectAuthorization):
                result["direct"]=s.get(UserPermission,(uid,permission)) is not None
            return result

    @router.post("/users/{uid}/decisions")
    def decisions(uid: Uid, data: Decisions, response: Response, user=Depends(current_user)):
        permit(response, user, "users.decisions", uid)
        if len(set(data.permissions)) != len(data.permissions):
            raise HTTPException(422, "Duplicate permissions", headers=safe)
        with service.db.transaction() as s:
            existing(s, User, uid)
            if isinstance(service,DirectAuthorization):
                effective=service._effective(uid)
                granted=set(s.scalars(select(effective.c.permission).where(effective.c.permission.in_(data.permissions))))
            else:
                granted = set(s.scalars(select(RoleGrant.permission).join(UserRole, UserRole.role == RoleGrant.role).where(UserRole.user_id == uid, RoleGrant.permission.in_(data.permissions)).distinct()))
        return {"decisions": {p: p in granted for p in data.permissions}}

    return router
