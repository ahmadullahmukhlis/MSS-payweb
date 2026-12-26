import pytest
from pyweb.database import Database
from pyweb.auth import User
from pyweb.authorization import Role,Permission,RoleGrant,UserRole
from pyweb.direct_authorization import DirectAuthorization,UserPermission

@pytest.fixture
def access(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"access.db"))
    for model in (User,Role,Permission,RoleGrant,UserRole,UserPermission):model.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=n,email=f"{n}@example.test",password_hash="unused") for n in (1,2,3)])
    a=DirectAuthorization(db)
    a.create_roles(["reader","empty"])
    a.create_permissions(["read","write","export"])
    a.grant("reader","read")
    a.assign_many(1,["reader","empty"]);a.assign(2,"reader")
    a.grant_direct(1,["read","export"]);a.grant_direct(3,["read"])
    yield a
    db.dispose()

def test_effective_holders(access):
    assert access.permission_user_ids("read")== (1,2,3)
    assert access.permission_user_ids("read",after=1,limit=1)==(2,)
    assert access.permission_holder_page("read",limit=2)=={"data":[1,2],"next_after":2}
    assert access.permission_holder_page("read",after=2)=={"data":[3],"next_after":None}
    assert access.permission_user_count("read")==3
    assert access.direct_holder_ids("read")== (1,3)
    assert access.direct_holder_count("read")==2

def test_report_and_counts(access):
    assert access.user_access_report(1)=={"roles":("empty","reader"),"permissions":{"export":(),"read":("reader",)},"direct_permissions":("export","read")}
    assert access.access_counts(1)=={"roles":2,"direct":2,"effective":2}
    assert access.direct_count(2)==0 and access.effective_count(2)==1
    assert access.direct_permission_page(1,limit=1)=={"data":["export"],"next_after":"export"}
    assert access.direct_permission_page(1,after="export")=={"data":["read"],"next_after":None}
    assert access.revoke_all_direct(1)==2
    assert access.permissions(1)==["read"]
    assert access.direct_count(3)==1
    assert access.revoke_all_direct(1)==0

def test_invalid_queries(access):
    for call in (lambda:access.permission_user_ids("read",after=True),lambda:access.direct_holder_ids("read",limit=501),lambda:access.direct_permission_page(1,after="!"),lambda:access.permission_holder_page("read",limit=0),lambda:access.access_counts(True),lambda:access.revoke_all_direct(999)):
        with pytest.raises(ValueError):call()
