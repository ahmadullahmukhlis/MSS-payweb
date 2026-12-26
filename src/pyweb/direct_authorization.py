"""Explicit direct user grants; use DirectAuthorization for union-aware decisions."""
from sqlalchemy import String,ForeignKey,select,delete,update,union,func
from sqlalchemy.orm import Mapped,mapped_column
from .database import Model
from .authorization import Authorization,Permission,RoleGrant,UserRole,_name
from .auth import User

class UserPermission(Model):
    __tablename__="pyweb_user_permissions"
    user_id:Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),primary_key=True)
    permission:Mapped[str]=mapped_column(ForeignKey("pyweb_permissions.name",ondelete="CASCADE"),primary_key=True,index=True)

def _uid(value):
    if type(value) is not int or not 1<=value<2**63:raise ValueError("Invalid user identity")
    return value

def _selection(values,*,empty=False):
    if not isinstance(values,(tuple,list)) or not int(not empty)<=len(values)<=100:
        raise ValueError("Invalid permission selection")
    result=tuple(map(_name,values))
    if len(set(result))!=len(result):raise ValueError("Duplicate permissions")
    return set(result)

def _locked_user(s,uid):
    # Serialize direct grant writes on SQLite as well as server databases.
    if s.execute(update(User).where(User.id==uid).values(email=User.email)).rowcount!=1:
        raise ValueError("Unknown user")

class DirectAuthorization(Authorization):
    """Direct grants augment inherited role grants without changing legacy APIs."""
    def _replace(self,uid,values,mode):
        uid=_uid(uid);selected=_selection(values,empty=mode=="sync")
        with self.db.transaction() as s:
            _locked_user(s,uid)
            if mode!="revoke" and any(s.get(Permission,p) is None for p in selected):
                raise ValueError("Unknown permission")
            current=set(s.scalars(select(UserPermission.permission).where(UserPermission.user_id==uid)))
            target=current|selected if mode=="grant" else current-selected if mode=="revoke" else selected
            added,removed=target-current,current-target
            if removed:s.execute(delete(UserPermission).where(UserPermission.user_id==uid,UserPermission.permission.in_(removed)))
            s.add_all([UserPermission(user_id=uid,permission=p) for p in sorted(added)])
            return {"added":tuple(sorted(added)),"removed":tuple(sorted(removed))}
    def grant_direct(self,uid,permissions):
        return self._replace(uid,permissions,"grant")
    def revoke_direct(self,uid,permissions):
        return self._replace(uid,permissions,"revoke")
    def sync_direct(self,uid,permissions):
        return self._replace(uid,permissions,"sync")
    def direct_permissions(self,uid):
        with self.db.transaction() as s:
            return tuple(s.scalars(select(UserPermission.permission).where(UserPermission.user_id==_uid(uid)).order_by(UserPermission.permission)))
    def has_direct(self,uid,permission):
        with self.db.transaction() as s:
            return s.get(UserPermission,(_uid(uid),_name(permission))) is not None
    def _effective(self,uid):
        uid=_uid(uid)
        inherited=select(RoleGrant.permission.label("permission")).join(UserRole,UserRole.role==RoleGrant.role).where(UserRole.user_id==uid)
        direct=select(UserPermission.permission.label("permission")).where(UserPermission.user_id==uid)
        return union(inherited,direct).subquery()
    def permissions(self,uid):
        effective=self._effective(uid)
        with self.db.transaction() as s:return list(s.scalars(select(effective.c.permission).order_by(effective.c.permission)))
    def permission_page(self,uid,*,after="",limit=50):
        if after!="":_name(after)
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid permission page")
        effective=self._effective(uid)
        with self.db.transaction() as s:
            rows=list(s.scalars(select(effective.c.permission).where(effective.c.permission>after).order_by(effective.c.permission).limit(limit+1)))
        return {"data":rows[:limit],"next_after":rows[limit-1] if len(rows)>limit else None}
    def sources(self,uid,permission):
        uid=_uid(uid);permission=_name(permission)
        with self.db.transaction() as s:
            direct=s.get(UserPermission,(uid,permission)) is not None
            roles=tuple(s.scalars(select(UserRole.role).join(RoleGrant,RoleGrant.role==UserRole.role).where(UserRole.user_id==uid,RoleGrant.permission==permission).order_by(UserRole.role)))
        return {"direct":direct,"roles":roles,"allowed":direct or bool(roles)}
    def decisions(self,uid,permissions):
        selected=_selection(permissions)
        effective=self._effective(uid)
        with self.db.transaction() as s:
            granted=set(s.scalars(select(effective.c.permission).where(effective.c.permission.in_(selected))))
        return {p:p in granted for p in sorted(selected)}
    def permission_user_count(self,permission):
        permission=_name(permission)
        inherited=select(UserRole.user_id.label("uid")).join(RoleGrant,RoleGrant.role==UserRole.role).where(RoleGrant.permission==permission)
        direct=select(UserPermission.user_id.label("uid")).where(UserPermission.permission==permission)
        owners=union(inherited,direct).subquery()
        with self.db.transaction() as s:return s.scalar(select(func.count()).select_from(owners))

    def _holders(self,permission):
        permission=_name(permission)
        inherited=select(UserRole.user_id.label("uid")).join(RoleGrant,RoleGrant.role==UserRole.role).where(RoleGrant.permission==permission)
        direct=select(UserPermission.user_id.label("uid")).where(UserPermission.permission==permission)
        return union(inherited,direct).subquery()

    def permission_user_ids(self,permission,*,after=0,limit=100):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page")
        owners=self._holders(permission)
        with self.db.transaction() as s:
            return tuple(s.scalars(select(owners.c.uid).where(owners.c.uid>after).order_by(owners.c.uid).limit(limit)))

    def permission_holder_page(self,permission,*,after=0,limit=50):
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
        rows=self.permission_user_ids(permission,after=after,limit=limit+1)
        return {"data":list(rows[:limit]),"next_after":rows[limit-1] if len(rows)>limit else None}

    def direct_permission_page(self,uid,*,after="",limit=50):
        uid=_uid(uid)
        if after!="":_name(after)
        if type(limit) is not int or not 1<=limit<=100:raise ValueError("Invalid page")
        with self.db.transaction() as s:
            rows=list(s.scalars(select(UserPermission.permission).where(UserPermission.user_id==uid,UserPermission.permission>after).order_by(UserPermission.permission).limit(limit+1)))
        return {"data":rows[:limit],"next_after":rows[limit-1] if len(rows)>limit else None}

    def user_access_report(self,uid):
        uid=_uid(uid)
        with self.db.transaction() as s:
            rows=s.execute(select(UserRole.role,RoleGrant.permission).outerjoin(RoleGrant,RoleGrant.role==UserRole.role).where(UserRole.user_id==uid).order_by(UserRole.role,RoleGrant.permission)).all()
            roles=tuple(dict.fromkeys(role for role,_ in rows))
            permissions={}
            for role,p in rows:
                if p is not None:permissions.setdefault(p,[]).append(role)
            direct=tuple(s.scalars(select(UserPermission.permission).where(UserPermission.user_id==uid).order_by(UserPermission.permission)))
            effective=sorted(set(permissions)|set(direct))
            return {"roles":roles,"permissions":{p:tuple(permissions.get(p,())) for p in effective},"direct_permissions":direct}

    def direct_count(self,uid):
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(UserPermission).where(UserPermission.user_id==_uid(uid)))

    def effective_count(self,uid):
        effective=self._effective(uid)
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(effective))

    def direct_holder_count(self,permission):
        with self.db.transaction() as s:
            return s.scalar(select(func.count()).select_from(UserPermission).where(UserPermission.permission==_name(permission)))

    def direct_holder_ids(self,permission,*,after=0,limit=100):
        if type(after) is not int or not 0<=after<2**63 or type(limit) is not int or not 1<=limit<=500:
            raise ValueError("Invalid page")
        with self.db.transaction() as s:
            return tuple(s.scalars(select(UserPermission.user_id).where(UserPermission.permission==_name(permission),UserPermission.user_id>after).order_by(UserPermission.user_id).limit(limit)))

    def revoke_all_direct(self,uid):
        uid=_uid(uid)
        with self.db.transaction() as s:
            _locked_user(s,uid)
            return s.execute(delete(UserPermission).where(UserPermission.user_id==uid)).rowcount

    def access_counts(self,uid):
        uid=_uid(uid)
        with self.db.transaction() as s:
            effective=self._effective(uid)
            return {"roles":s.scalar(select(func.count()).select_from(UserRole).where(UserRole.user_id==uid)),
                    "direct":s.scalar(select(func.count()).select_from(UserPermission).where(UserPermission.user_id==uid)),
                    "effective":s.scalar(select(func.count()).select_from(effective))}
