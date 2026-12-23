
import pytest
from pyweb.auth import User
from pyweb.authorization import Authorization,Role,Permission,RoleGrant,UserRole
from pyweb.database import Database

def test_role_management():
    db=Database("sqlite://")
    for table in (User,Role,Permission,RoleGrant,UserRole):
        table.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            User.create(s,id=1,email="user@example.test",password_hash="test")
        auth=Authorization(db)
        assert auth.create_roles(["reader","editor"])==2
        assert auth.create_permissions(["read","edit"])==2
        assert auth.sync_roles(1,["reader","editor"])=={"added":("editor","reader"),"removed":()}
        assert auth.sync_role_permissions("reader",["read"])["added"]==("read",)
        auth.sync_role_permissions("editor",["read","edit"])
        assert auth.permission_sources(1,"read")==("editor","reader")
        assert auth.permission_user_ids("read")== (1,)
        assert auth.decisions(1,["read","missing"])=={"read":True,"missing":False}
        assert auth.user_access_report(1)=={"roles":("editor","reader"),"permissions":{"edit":("editor",),"read":("editor","reader")}}
        with pytest.raises(ValueError):
            auth.sync_roles(1,["missing"])
        assert set(auth.roles(1))=={"reader","editor"}
        assert auth.sync_roles(1,["reader"])["removed"]==("editor",)
        assert not auth.allows(1,"edit")
        assert auth.delete_permission("read")
        assert not auth.allows(1,"read")
        assert auth.delete_role("reader")
        assert auth.roles(1)==[]
    finally:
        db.dispose()
