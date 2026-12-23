import pytest
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb.tenant_query_boundary import *
class TenantItemDec23F(Model):
    __tablename__="tenant_item_dec23f"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    tenant_id:Mapped[int]=mapped_column(Integer)
    name:Mapped[str]=mapped_column(String)
@pytest.fixture
def access():
    e=create_engine("sqlite://");TenantItemDec23F.__table__.create(e)
    with Session(e) as s,s.begin():
        s.add_all([TenantItemDec23F(id=1,tenant_id=1,name="a"),TenantItemDec23F(id=2,tenant_id=2,name="b")]);s.flush()
        yield TenantAccess(s,TenantItemDec23F,1)
    e.dispose()
def test_columns(access):
    assert tenant_identity_columns(access,1)[0][1]==1
def test_find(access):
    assert tenant_find(access,2) is None
def test_require(access):
    with pytest.raises(LookupError): tenant_require(access,2)
def test_many(access):
    assert [v.id for v in tenant_find_many(access,[1,2])]==[1]
def test_validate(access):
    with pytest.raises(PermissionError): tenant_validate_patch(access,{"tenant_id":2},allowed=["tenant_id"])
def test_patch(access):
    assert tenant_patch(access,1,{"name":"new"},allowed=["name"]).name=="new"
    with pytest.raises(LookupError): tenant_patch(access,2,{"name":"new"},allowed=["name"])
def test_authorized(access):
    with pytest.raises(PermissionError): tenant_patch_authorized(access,1,{"name":"new"},allowed=["name"],actor="u",authorize=lambda *a:False)
def test_create(access):
    assert tenant_create_checked(access,{"name":"new"},allowed=["name"]).tenant_id==1
def test_exists(access):
    assert tenant_exists(access,1) and not tenant_exists(access,2)
def test_project(access):
    assert tenant_project(access,1,["name"])=={"name":"a"}
