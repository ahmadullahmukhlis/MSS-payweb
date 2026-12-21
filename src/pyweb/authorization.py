"""Persistent roles and permissions; mutations are trusted administrator operations."""
import re
from sqlalchemy import String,ForeignKey,select,delete
from sqlalchemy.orm import Mapped,mapped_column
from fastapi import Depends,HTTPException
from .database import Model
from .auth import User
class Role(Model):
    __tablename__="pyweb_roles"
    name:Mapped[str]=mapped_column(String(100),primary_key=True)
class Permission(Model):
    __tablename__="pyweb_permissions"
    name:Mapped[str]=mapped_column(String(100),primary_key=True)
class RoleGrant(Model):
    __tablename__="pyweb_role_grants"
    role:Mapped[str]=mapped_column(ForeignKey("pyweb_roles.name",ondelete="CASCADE"),primary_key=True)
    permission:Mapped[str]=mapped_column(ForeignKey("pyweb_permissions.name",ondelete="CASCADE"),primary_key=True)
class UserRole(Model):
    __tablename__="pyweb_user_roles"
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),primary_key=True)
    role:Mapped[str]=mapped_column(ForeignKey("pyweb_roles.name",ondelete="CASCADE"),primary_key=True)
def _name(value):
    if not isinstance(value,str) or not re.fullmatch(r"[a-z][a-z0-9_.:-]{0,99}",value):raise ValueError("Invalid authorization name")
    return value
class Authorization:
    def __init__(self,db):self.db=db
    def create_role(self,name):
        with self.db.transaction() as s:s.add(Role(name=_name(name)))
    def create_permission(self,name):
        with self.db.transaction() as s:s.add(Permission(name=_name(name)))
    def grant(self,role,permission):
        with self.db.transaction() as s:s.merge(RoleGrant(role=_name(role),permission=_name(permission)))
    def revoke(self,role,permission):
        with self.db.transaction() as s:return bool(s.execute(delete(RoleGrant).where(RoleGrant.role==role,RoleGrant.permission==permission)).rowcount)
    def assign(self,uid,role):
        with self.db.transaction() as s:s.merge(UserRole(user_id=uid,role=_name(role)))
    def unassign(self,uid,role):
        with self.db.transaction() as s:return bool(s.execute(delete(UserRole).where(UserRole.user_id==uid,UserRole.role==role)).rowcount)
    def roles(self,uid):
        with self.db.transaction() as s:return list(s.scalars(select(UserRole.role).where(UserRole.user_id==uid).order_by(UserRole.role)))
    def permissions(self,uid):
        with self.db.transaction() as s:return list(s.scalars(select(RoleGrant.permission).join(UserRole,UserRole.role==RoleGrant.role).where(UserRole.user_id==uid).distinct().order_by(RoleGrant.permission)))
    def allows(self,uid,permission):return _name(permission) in self.permissions(uid)
    def allows_all(self,uid,*permissions):
        if not permissions:raise ValueError("Permissions required")
        return set(map(_name,permissions)).issubset(self.permissions(uid))
    def allows_any(self,uid,*permissions):
        if not permissions:raise ValueError("Permissions required")
        return bool(set(map(_name,permissions)).intersection(self.permissions(uid)))
    def role_exists(self,name):
        with self.db.transaction() as s: return s.get(Role,_name(name)) is not None

    def permission_exists(self,name):
        with self.db.transaction() as s: return s.get(Permission,_name(name)) is not None

    def role_names(self):
        with self.db.transaction() as s: return tuple(s.scalars(select(Role.name).order_by(Role.name)))

    def permission_names(self):
        with self.db.transaction() as s: return tuple(s.scalars(select(Permission.name).order_by(Permission.name)))

    def role_permissions(self,role):
        with self.db.transaction() as s: return tuple(s.scalars(select(RoleGrant.permission).where(RoleGrant.role==_name(role)).order_by(RoleGrant.permission)))

    def permission_roles(self,permission):
        with self.db.transaction() as s: return tuple(s.scalars(select(RoleGrant.role).where(RoleGrant.permission==_name(permission)).order_by(RoleGrant.role)))

    def role_has_permission(self,role,permission):
        with self.db.transaction() as s: return s.get(RoleGrant,(_name(role),_name(permission))) is not None

    def grant_many(self,role,permissions):
        role=_name(role)
        if not isinstance(permissions,(tuple,list)) or not 1<=len(permissions)<=100: raise ValueError('Invalid permissions')
        selected=tuple(map(_name,permissions))
        if len(set(selected))!=len(selected): raise ValueError('Duplicate permissions')
        with self.db.transaction() as s:
            if s.get(Role,role) is None or any(s.get(Permission,p) is None for p in selected): raise ValueError('Unknown role or permission')
            for p in selected: s.merge(RoleGrant(role=role,permission=p))
        return len(selected)

    def revoke_many(self,role,permissions):
        role=_name(role)
        if not isinstance(permissions,(list,tuple)) or not 1<=len(permissions)<=100: raise ValueError('Invalid permissions')
        selected=tuple(map(_name,permissions))
        if len(set(selected))!=len(selected): raise ValueError('Duplicate permissions')
        with self.db.transaction() as s: return s.execute(delete(RoleGrant).where(RoleGrant.role==role,RoleGrant.permission.in_(selected))).rowcount

    def role_catalog(self):
        with self.db.transaction() as s:
            result={name:[] for name in s.scalars(select(Role.name).order_by(Role.name))}
            for role,permission in s.execute(select(RoleGrant.role,RoleGrant.permission).order_by(RoleGrant.role,RoleGrant.permission)): result[role].append(permission)
            return {role:tuple(permissions) for role,permissions in result.items()}

    def require(self,auth,*permissions):
        if not permissions:raise ValueError("Permissions required")
        required=tuple(map(_name,permissions))
        def dependency(user=Depends(auth.current_user)):
            if not self.allows_all(user["id"],*required):raise HTTPException(403,"Forbidden")
            return user
        return dependency
