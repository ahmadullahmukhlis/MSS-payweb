import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, Mapped, mapped_column
from pyweb.database import Model
from pyweb import tenant_query_boundary as m

class TenantWidget20261223(Model):
    __tablename__ = "tenant_widget_20261223"
    id: Mapped[int] = mapped_column(primary_key=True)
    tenant_id: Mapped[int]
    name: Mapped[str]
    version: Mapped[int]

@pytest.fixture
def access():
    engine=create_engine("sqlite://")
    TenantWidget20261223.__table__.create(engine)
    with Session(engine) as s:
        s.add_all([TenantWidget20261223(id=1,tenant_id=1,name="a",version=1),TenantWidget20261223(id=2,tenant_id=2,name="b",version=1)])
        s.flush()
        yield m.TenantAccess(s,TenantWidget20261223,1)
    engine.dispose()

from sqlalchemy import select

def test_tenant_primary_key(access):
    assert m.tenant_primary_key(access).name=='id'

def test_tenant_find_many(access):
    assert [x.id for x in m.tenant_find_many(access,[1,2])]==[1]

def test_tenant_require_record(access):
    with pytest.raises(LookupError): m.tenant_require_record(access,2)

def test_tenant_page(access):
    assert m.tenant_page(access,size=1)[1] is False

def test_tenant_allowed_values(access):
    with pytest.raises(ValueError): m.tenant_allowed_values(access,{'tenant_id':2},allowed=['tenant_id'])

def test_tenant_update(access):
    assert m.tenant_update(access,1,{'name':'c'},allowed=['name']).name=='c'

def test_tenant_compare_update(access):
    assert m.tenant_compare_update(access,1,{'version':1},{'version':2},allowed=['version'])
    assert not m.tenant_compare_update(access,2,{'version':1},{'version':2},allowed=['version'])

def test_tenant_update_batch(access):
    with pytest.raises(LookupError): m.tenant_update_batch(access,{1:{'name':'x'},2:{'name':'y'}},allowed=['name'])
    assert access.find(1).name=='a'

def test_tenant_project(access):
    assert m.tenant_project(access,1,['name'])=={'name':'a'}

def test_tenant_count(access):
    assert m.tenant_count(access)==1
