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
        self.grant_many(role,[permission])
    def revoke(self,role,permission):
        return bool(self.revoke_many(role,[permission]))
    def assign(self,uid,role):
        self.assign_many(uid,[role])
    def unassign(self,uid,role):
        return bool(self.unassign_many(uid,[role]))
    def roles(self,uid):
        if type(uid) is not int or not 1<=uid<2**63:
            raise ValueError('Invalid user identity')
        with self.db.transaction() as s:return list(s.scalars(select(UserRole.role).where(UserRole.user_id==uid).order_by(UserRole.role)))
    def permissions(self,uid):
        if type(uid) is not int or not 1<=uid<2**63:
            raise ValueError('Invalid user identity')
        with self.db.transaction() as s:
            result=s.scalars(select(RoleGrant.permission).join(UserRole,UserRole.role==RoleGrant.role).where(UserRole.user_id==uid).distinct().order_by(RoleGrant.permission))
            try:return list(result)
            finally:result.close()
    def allows(self,uid,permission):return _name(permission) in self.permissions(uid)
    def allows_all(self,uid,*permissions):
        if not 1<=len(permissions)<=100:raise ValueError("Permissions required (1 to 100)")
        return set(map(_name,permissions)).issubset(self.permissions(uid))
    def allows_any(self,uid,*permissions):
        if not 1<=len(permissions)<=100:raise ValueError("Permissions required (1 to 100)")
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

    def has_role(self,uid,role):
        return _name(role) in self.roles(uid)

    def has_all_roles(self,uid,*roles):
        if not 1<=len(roles)<=100: raise ValueError('Roles required (1 to 100)')
        return set(map(_name,roles))<=set(self.roles(uid))

    def has_any_role(self,uid,*roles):
        if not 1<=len(roles)<=100: raise ValueError('Roles required (1 to 100)')
        return bool(set(map(_name,roles))&set(self.roles(uid)))

    def assign_many(self,uid,roles):
        if type(uid) is not int or not 1<=uid<2**63 or not isinstance(roles,(list,tuple)) or not 1<=len(roles)<=100: raise ValueError('Invalid role selection')
        selected=tuple(map(_name,roles))
        if len(set(selected))!=len(selected): raise ValueError('Duplicate role')
        with self.db.transaction() as s:
            if s.get(User,uid) is None or any(s.get(Role,r) is None for r in selected): raise ValueError('Unknown user or role')
            for role in selected: s.merge(UserRole(user_id=uid,role=role))
        return len(selected)

    def unassign_many(self,uid,roles):
        if type(uid) is not int or not 1<=uid<2**63 or not isinstance(roles,(list,tuple)) or not 1<=len(roles)<=100: raise ValueError('Invalid role selection')
        selected=tuple(map(_name,roles))
        if len(set(selected))!=len(selected): raise ValueError('Duplicate role')
        with self.db.transaction() as s:
            result=s.execute(delete(UserRole).where(UserRole.user_id==uid,UserRole.role.in_(selected)))
            try:return result.rowcount
            finally:result.close()

    def role_user_ids(self,role,*,after=0,limit=100):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500: raise ValueError('Invalid page')
        role=_name(role)
        with self.db.transaction() as s:
            result=s.scalars(select(UserRole.user_id).where(UserRole.role==role,UserRole.user_id>after).order_by(UserRole.user_id).limit(limit))
            try:return tuple(result)
            finally:result.close()

    def role_user_count(self,role):
        from sqlalchemy import func
        with self.db.transaction() as s: return s.scalar(select(func.count()).select_from(UserRole).where(UserRole.role==_name(role)))

    def permission_user_count(self,permission):
        from sqlalchemy import func
        with self.db.transaction() as s: return s.scalar(select(func.count(UserRole.user_id.distinct())).join(RoleGrant,RoleGrant.role==UserRole.role).where(RoleGrant.permission==_name(permission)))

    def missing_permissions(self,uid,*permissions):
        if type(uid) is not int or not 1<=uid<2**63:raise ValueError("Invalid user identity")
        if len(permissions)>100:raise ValueError("Invalid permission selection")
        selected=tuple(dict.fromkeys(map(_name,permissions)))
        if not selected:return ()
        current=set(self.permissions(uid))
        return tuple(p for p in selected if p not in current)

    def revoke_all_roles(self,uid):
        if type(uid) is not int or not 1<=uid<2**63: raise ValueError('Invalid user identity')
        with self.db.transaction() as s:
            result=s.execute(delete(UserRole).where(UserRole.user_id==uid))
            try:return result.rowcount
            finally:result.close()

    def require(self,auth,*permissions):
        if not 1<=len(permissions)<=100:raise ValueError("Permissions required (1 to 100)")
        required=tuple(map(_name,permissions))
        def dependency(user=Depends(auth.current_user)):
            if not self.allows_all(user["id"],*required):raise HTTPException(403,"Forbidden")
            return user
        return dependency


    def require_any(self,auth,*permissions):
        if not 1<=len(permissions)<=100:
            raise ValueError("Permissions required")
        required=tuple(map(_name,permissions))
        if len(set(required))!=len(required):
            raise ValueError("Duplicate permission")
        def dependency(user=Depends(auth.current_user)):
            if not self.allows_any(user["id"],*required):
                raise HTTPException(403,"Forbidden")
            return user
        return dependency

    def require_roles(self,auth,*roles,any_role=False):
        if type(any_role) is not bool or not 1<=len(roles)<=100:
            raise ValueError("Invalid role policy")
        required=tuple(map(_name,roles))
        if len(set(required))!=len(required):
            raise ValueError("Duplicate role")
        def dependency(user=Depends(auth.current_user)):
            check=self.has_any_role if any_role else self.has_all_roles
            if not check(user["id"],*required):
                raise HTTPException(403,"Forbidden")
            return user
        return dependency

    def require_access(self,auth,*,roles,permissions):
        if not isinstance(roles,(list,tuple)) or not isinstance(permissions,(list,tuple)) or not 1<=len(roles)<=100 or not 1<=len(permissions)<=100:raise ValueError("Invalid access policy")
        r=tuple(map(_name,roles));p=tuple(map(_name,permissions))
        if len(set(r))!=len(r) or len(set(p))!=len(p):raise ValueError("Duplicate access policy")
        def dependency(user=Depends(auth.current_user)):
            report=self.user_access_report(user["id"])
            if not set(r)<=set(report["roles"]) or not set(p)<=set(report["permissions"]):
                raise HTTPException(403,"Forbidden")
            return user
        return dependency

    def create_roles(self,names):
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100:
            raise ValueError("Invalid role selection")
        names=tuple(map(_name,names))
        if len(set(names))!=len(names):
            raise ValueError("Duplicate role")
        with self.db.transaction() as s:
            s.add_all([Role(name=n) for n in names])
        return len(names)

    def create_permissions(self,names):
        if not isinstance(names,(tuple,list)) or not 1<=len(names)<=100:
            raise ValueError("Invalid permission selection")
        names=tuple(map(_name,names))
        if len(set(names))!=len(names):
            raise ValueError("Duplicate permission")
        with self.db.transaction() as s:
            s.add_all([Permission(name=n) for n in names])
        return len(names)

    def delete_role(self,name):
        with self.db.transaction() as s:
            return s.execute(delete(Role).where(Role.name==_name(name))).rowcount==1

    def delete_permission(self,name):
        with self.db.transaction() as s:
            return s.execute(delete(Permission).where(Permission.name==_name(name))).rowcount==1

    def sync_roles(self,uid,roles):
        if type(uid) is not int or not 1<=uid<2**63 or not isinstance(roles,(tuple,list)) or len(roles)>100:
            raise ValueError("Invalid role selection")
        selected=tuple(map(_name,roles))
        if len(set(selected))!=len(selected):
            raise ValueError("Duplicate role")
        with self.db.transaction() as s:
            user=s.scalar(select(User).where(User.id==uid).with_for_update())
            if user is None or any(s.get(Role,r) is None for r in selected):
                raise ValueError("Unknown user or role")
            result=s.scalars(select(UserRole.role).where(UserRole.user_id==uid))
            try:current=set(result)
            finally:result.close()
            added,removed=set(selected)-current,current-set(selected)
            if removed:
                result=s.execute(delete(UserRole).where(UserRole.user_id==uid,UserRole.role.in_(removed)))
                result.close()
            for role in sorted(added):
                s.add(UserRole(user_id=uid,role=role))
        return {"added":tuple(sorted(added)),"removed":tuple(sorted(removed))}

    def sync_role_permissions(self,role,permissions):
        role=_name(role)
        if not isinstance(permissions,(tuple,list)) or len(permissions)>100:
            raise ValueError("Invalid permission selection")
        selected=tuple(map(_name,permissions))
        if len(set(selected))!=len(selected):
            raise ValueError("Duplicate permission")
        with self.db.transaction() as s:
            row=s.scalar(select(Role).where(Role.name==role).with_for_update())
            if row is None or any(s.get(Permission,p) is None for p in selected):
                raise ValueError("Unknown role or permission")
            result=s.scalars(select(RoleGrant.permission).where(RoleGrant.role==role))
            try:current=set(result)
            finally:result.close()
            added,removed=set(selected)-current,current-set(selected)
            if removed:
                result=s.execute(delete(RoleGrant).where(RoleGrant.role==role,RoleGrant.permission.in_(removed)))
                result.close()
            for permission in sorted(added):
                s.add(RoleGrant(role=role,permission=permission))
        return {"added":tuple(sorted(added)),"removed":tuple(sorted(removed))}

    def permission_sources(self,uid,permission):
        if type(uid) is not int or not 1<=uid<2**63:
            raise ValueError("Invalid user identity")
        with self.db.transaction() as s:
            return tuple(s.scalars(select(UserRole.role).join(RoleGrant,RoleGrant.role==UserRole.role).where(UserRole.user_id==uid,RoleGrant.permission==_name(permission)).order_by(UserRole.role)))

    def permission_user_ids(self,permission,*,after=0,limit=100):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page")
        with self.db.transaction() as s:
            stmt=select(UserRole.user_id).join(RoleGrant,RoleGrant.role==UserRole.role).where(RoleGrant.permission==_name(permission),UserRole.user_id>after).distinct().order_by(UserRole.user_id).limit(limit)
            return tuple(s.scalars(stmt))

    def decisions(self,uid,permissions):
        if type(uid) is not int or not 1<=uid<2**63 or not isinstance(permissions,(list,tuple)) or len(permissions)>100:
            raise ValueError("Invalid permission selection")
        selected=tuple(map(_name,permissions))
        if len(set(selected))!=len(selected):
            raise ValueError("Duplicate permission")
        if not selected:return {}
        current=set(self.permissions(uid))
        return {p:p in current for p in selected}

    def shared_permissions(self,user_ids):
        if not isinstance(user_ids,(list,tuple)) or not 1<=len(user_ids)<=100 or any(type(i) is not int or not 1<=i<2**63 for i in user_ids) or len(set(user_ids))!=len(user_ids):
            raise ValueError("Invalid user selection")
        from sqlalchemy import func
        with self.db.transaction() as s:
            stmt=select(RoleGrant.permission).join(UserRole,UserRole.role==RoleGrant.role).where(UserRole.user_id.in_(user_ids)).group_by(RoleGrant.permission).having(func.count(UserRole.user_id.distinct())==len(user_ids)).order_by(RoleGrant.permission)
            return tuple(s.scalars(stmt))

    def permission_role_coverage(self,permissions):
        if not isinstance(permissions,(list,tuple)) or not 1<=len(permissions)<=100:
            raise ValueError("Invalid permission selection")
        selected=tuple(map(_name,permissions))
        if len(set(selected))!=len(selected):raise ValueError("Duplicate permission")
        with self.db.transaction() as s:
            rows=s.execute(select(RoleGrant.permission,RoleGrant.role).where(RoleGrant.permission.in_(selected)).order_by(RoleGrant.role)).all()
        result={p:[] for p in selected}
        for permission,role in rows:result[permission].append(role)
        return {p:tuple(roles) for p,roles in result.items()}

    def compare_role_permissions(self,left,right):
        left,right=_name(left),_name(right)
        with self.db.transaction() as s:
            if s.get(Role,left) is None or s.get(Role,right) is None:
                raise ValueError("Unknown role")
            rows=s.execute(select(RoleGrant.role,RoleGrant.permission).where(RoleGrant.role.in_((left,right)))).all()
        a={p for r,p in rows if r==left}
        b={p for r,p in rows if r==right}
        return {"shared":tuple(sorted(a&b)),"left_only":tuple(sorted(a-b)),"right_only":tuple(sorted(b-a))}

    def user_access_report(self,uid):
        if type(uid) is not int or not 1<=uid<2**63:
            raise ValueError("Invalid user identity")
        with self.db.transaction() as s:
            rows=s.execute(select(UserRole.role,RoleGrant.permission).outerjoin(RoleGrant,RoleGrant.role==UserRole.role).where(UserRole.user_id==uid).order_by(UserRole.role,RoleGrant.permission)).all()
        roles=tuple(dict.fromkeys(role for role,_ in rows))
        permissions={}
        for role,p in rows:
            if p is not None:
                permissions.setdefault(p,[]).append(role)
        return {"roles":roles,"permissions":{p:tuple(v) for p,v in sorted(permissions.items())}}

    def permission_impact(self, permissions, *, after=0, limit=100, require_all=False):
        """Page distinct users affected by any or all of the selected permissions."""
        from sqlalchemy import func
        if not isinstance(permissions, (list, tuple)) or not 1 <= len(permissions) <= 100:
            raise ValueError("Invalid permission selection")
        selected = tuple(map(_name, permissions))
        if len(set(selected)) != len(selected):
            raise ValueError("Duplicate permission")
        if type(after) is not int or not 0 <= after < 2**63:
            raise ValueError("Invalid cursor")
        if type(limit) is not int or not 1 <= limit <= 500:
            raise ValueError("Invalid page size")
        if type(require_all) is not bool:
            raise ValueError("Invalid matching policy")
        stmt = (
            select(UserRole.user_id)
            .join(RoleGrant, RoleGrant.role == UserRole.role)
            .where(UserRole.user_id > after, RoleGrant.permission.in_(selected))
            .group_by(UserRole.user_id)
        )
        if require_all:
            stmt = stmt.having(func.count(RoleGrant.permission.distinct()) == len(selected))
        with self.db.transaction() as session:
            ids = tuple(session.scalars(stmt.order_by(UserRole.user_id).limit(limit + 1)))
        page = ids[:limit]
        return {
            "user_ids": page,
            "next_cursor": page[-1] if len(ids) > limit else None,
        }

    def preview_role_permission_change(self, role, permissions):
        """Report grant changes and effective access impact without mutating data.

        Counts are advisory: concurrent changes can invalidate a preview.
        """
        from sqlalchemy import func, exists
        from sqlalchemy.orm import aliased
        role = _name(role)
        if not isinstance(permissions, (list, tuple)) or len(permissions) > 100:
            raise ValueError("Invalid permission selection")
        selected = tuple(map(_name, permissions))
        if len(set(selected)) != len(selected):
            raise ValueError("Duplicate permission")
        with self.db.transaction() as session:
            if session.get(Role, role) is None:
                raise ValueError("Unknown role")
            if selected:
                known = set(session.scalars(select(Permission.name).where(Permission.name.in_(selected))))
                if known != set(selected):
                    raise ValueError("Unknown permission")
            current = set(session.scalars(select(RoleGrant.permission).where(RoleGrant.role == role)))
            added = set(selected) - current
            removed = current - set(selected)
            member_count = session.scalar(select(func.count()).select_from(UserRole).where(UserRole.role == role))
            alternative = aliased(UserRole)
            grant = aliased(RoleGrant)
            def count_affected(permission):
                other_grant = exists(
                    select(1).select_from(alternative)
                    .join(grant, grant.role == alternative.role)
                    .where(alternative.user_id == UserRole.user_id,
                           alternative.role != role, grant.permission == permission)
                    .correlate(UserRole)
                )
                return session.scalar(select(func.count()).select_from(UserRole)
                                      .where(UserRole.role == role, ~other_grant))
            return {
                "role": role,
                "member_count": member_count,
                "added": {p: count_affected(p) for p in sorted(added)},
                "removed": {p: count_affected(p) for p in sorted(removed)},
                "unchanged": tuple(sorted(current & set(selected))),
            }

    def role_coverage_report(self, roles):
        """Return bounded role membership and grant counts, including empty roles."""
        from sqlalchemy import func
        if not isinstance(roles, (list, tuple)) or not 1 <= len(roles) <= 100:
            raise ValueError("Invalid role selection")
        names = tuple(map(_name, roles))
        if len(set(names)) != len(names):
            raise ValueError("Duplicate role")
        members = select(UserRole.role.label("role"), func.count().label("total")).where(
            UserRole.role.in_(names)).group_by(UserRole.role).subquery()
        grants = select(RoleGrant.role.label("role"), func.count().label("total")).where(
            RoleGrant.role.in_(names)).group_by(RoleGrant.role).subquery()
        stmt = (select(Role.name, func.coalesce(members.c.total, 0),
                       func.coalesce(grants.c.total, 0))
                .outerjoin(members, members.c.role == Role.name)
                .outerjoin(grants, grants.c.role == Role.name)
                .where(Role.name.in_(names)).order_by(Role.name))
        with self.db.transaction() as session:
            rows = session.execute(stmt).all()
        return {name: {"members": users, "permissions": permissions}
                for name, users, permissions in rows}


    def permission_matrix(self, user_ids, permissions):
        """Evaluate explicit permissions for selected users in one database query."""
        if not isinstance(user_ids, (list, tuple)) or not 1 <= len(user_ids) <= 100 or any(
                type(uid) is not int or not 1 <= uid < 2**63 for uid in user_ids) or len(set(user_ids)) != len(user_ids):
            raise ValueError("Invalid user selection")
        if not isinstance(permissions, (list, tuple)) or not 1 <= len(permissions) <= 100:
            raise ValueError("Invalid permission selection")
        names = tuple(map(_name, permissions))
        if len(set(names)) != len(names):
            raise ValueError("Duplicate permission")
        matrix = {uid: dict.fromkeys(names, False) for uid in user_ids}
        stmt = (select(UserRole.user_id, RoleGrant.permission)
                .join(RoleGrant, RoleGrant.role == UserRole.role)
                .where(UserRole.user_id.in_(user_ids), RoleGrant.permission.in_(names)).distinct())
        with self.db.transaction() as session:
            for uid, permission in session.execute(stmt):
                matrix[uid][permission] = True
        return matrix

    def unassigned_permissions(self, *, after=None, limit=100):
        """Page registered permissions not granted to any role."""
        from sqlalchemy import exists
        if type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page size")
        stmt=select(Permission.name).where(~exists(select(1).where(RoleGrant.permission==Permission.name)))
        if after is not None:
            stmt=stmt.where(Permission.name>_name(after))
        with self.db.transaction() as session:
            names=tuple(session.scalars(stmt.order_by(Permission.name).limit(limit+1)))
        page=names[:limit]
        return {"permissions":page,"next_cursor":page[-1] if len(names)>limit else None}

    def empty_roles(self, *, after=None, limit=100):
        """List registered roles with no assigned users using keyset pagination."""
        from sqlalchemy import exists
        if type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page size")
        stmt=select(Role.name).where(~exists(select(1).where(UserRole.role==Role.name)))
        if after is not None:
            stmt=stmt.where(Role.name>_name(after))
        with self.db.transaction() as session:
            names=tuple(session.scalars(stmt.order_by(Role.name).limit(limit+1)))
        page=names[:limit]
        return {"roles":page,"next_cursor":page[-1] if len(names)>limit else None}

    def permissionless_roles(self, *, after=None, limit=100):
        """Page registered roles that grant no permissions."""
        from sqlalchemy import exists
        if type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page size")
        stmt=select(Role.name).where(~exists(select(1).where(RoleGrant.role==Role.name)))
        if after is not None:
            stmt=stmt.where(Role.name>_name(after))
        with self.db.transaction() as session:
            rows=tuple(session.scalars(stmt.order_by(Role.name).limit(limit+1)))
        page=rows[:limit]
        return {"roles":page,"next_cursor":page[-1] if len(rows)>limit else None}
