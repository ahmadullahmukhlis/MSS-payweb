from importlib.resources import files
import pytest
from sqlalchemy import inspect,delete
from pyweb.auth import User
from pyweb.database import Database
from pyweb.authorization import Authorization
from pyweb.direct_authorization import DirectAuthorization
from pyweb.migrations import Migrator

MIGRATION="0019_authorization_schema.py"
@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite://")
    User.__table__.create(db.engine)
    template=files("pyweb").joinpath("templates","application","database","migrations",MIGRATION+".tmpl")
    (tmp_path/MIGRATION).write_bytes(template.read_bytes())
    migrator=Migrator(db,tmp_path)
    migrator.upgrade()
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
    auth=DirectAuthorization(db)
    auth.create_roles(["editor"])
    auth.create_permissions(["read","write","export"])
    auth.grant_many("editor",["read","write"])
    auth.assign(1,"editor")
    yield db,auth,migrator
    db.dispose()

def test_generated_schema_and_roles(setup):
    db,auth,migrator=setup
    assert set(("pyweb_roles","pyweb_permissions","pyweb_role_grants","pyweb_user_roles","pyweb_user_permissions"))<=set(inspect(db.engine).get_table_names())
    assert Authorization(db).permissions(1)==["read","write"]
    assert migrator.history()==[MIGRATION]

def test_direct_grant_union_and_sources(setup):
    db,auth,_=setup
    assert auth.grant_direct(1,["read","export"])=={"added":("export","read"),"removed":()}
    assert auth.grant_direct(1,["read"])=={"added":(),"removed":()}
    assert auth.direct_permissions(1)==("export","read")
    assert auth.has_direct(1,"read")
    assert auth.permissions(1)==["export","read","write"]
    assert auth.sources(1,"read")=={"direct":True,"roles":("editor",),"allowed":True}
    assert auth.permission_page(1,limit=2)=={"data":["export","read"],"next_after":"read"}
    assert auth.permission_page(1,after="read")=={"data":["write"],"next_after":None}
    assert auth.decisions(1,["export","unknown"])=={"export":True,"unknown":False}
    assert auth.allows_all(1,"read","export")
    assert auth.revoke_direct(1,["read"])["removed"]==("read",)
    assert auth.allows(1,"read") and not auth.has_direct(1,"read")
    auth.grant_direct(2,["read"])
    assert auth.permission_user_count("read")==2

def test_sync_validation_and_cascade(setup):
    db,auth,_=setup
    auth.grant_direct(1,["export"])
    with pytest.raises(ValueError):auth.sync_direct(1,["unknown"])
    assert auth.direct_permissions(1)==("export",)
    with pytest.raises(ValueError):auth.grant_direct(1,["read","read"])
    with pytest.raises(ValueError):auth.grant_direct(True,["read"])
    assert auth.sync_direct(1,["read"])=={"added":("read",),"removed":("export",)}
    assert auth.sync_direct(1,[])["removed"]==("read",)
    auth.grant_direct(2,["export"])
    auth.delete_permission("export")
    assert auth.direct_permissions(2)==()
    auth.grant_direct(2,["read"])
    with db.transaction() as s:s.execute(delete(User).where(User.id==2))
    assert auth.direct_permissions(2)==()

def test_migration_rollback(setup):
    db,auth,migrator=setup
    migrator.rollback_steps()
    names=inspect(db.engine).get_table_names()
    assert "users" in names
    assert "pyweb_user_permissions" not in names and "pyweb_roles" not in names
