import pytest
from contextlib import contextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, Mapped, mapped_column
from fastapi import HTTPException
from pyweb.database import Model
from pyweb import nova_resources as m
class NovaWidget20261223(Model):
    __tablename__='nova_widget_20261223'
    id: Mapped[int]=mapped_column(primary_key=True)
    tenant: Mapped[int]
    name: Mapped[str]
class DB:
    def __init__(self,engine):self.engine=engine
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s:
            with s.begin():yield s
@pytest.fixture
def service():
    e=create_engine('sqlite://')
    NovaWidget20261223.__table__.create(e)
    db=DB(e)
    with db.transaction() as s:s.add_all([NovaWidget20261223(id=1,tenant=1,name='a'),NovaWidget20261223(id=2,tenant=2,name='b')])
    yield m.AdminResources(db,{'widgets':m.Resource(NovaWidget20261223,('name',),lambda u:NovaWidget20261223.tenant==u,lambda u,op:u==1)})
    e.dispose()

def test_authorized_resource(service):
    with pytest.raises(HTTPException):m.authorized_resource(service,2,'widgets')

def test_resource_fields(service):
    with pytest.raises(ValueError):m.resource_fields(service.resources['widgets'],['tenant'])

def test_resource_predicates(service):
    assert len(m.resource_predicates(service.resources['widgets'],1))==1

def test_resource_projection_statement(service):
    assert 'tenant' in str(m.resource_projection_statement(service.resources['widgets'],1))

def test_resource_count(service):
    assert m.resource_count(service,1,'widgets')==1

def test_resource_project_page(service):
    assert m.resource_project_page(service,1,'widgets')['data']==[{'id':1,'fields':{'name':'a'}}]

def test_resource_identity_selection(service):
    assert m.resource_identity_selection([1,1,2])==(1,2)

def test_resource_project_many(service):
    assert len(m.resource_project_many(service,1,'widgets',[1,2]))==1

def test_resource_require_many(service):
    with pytest.raises(HTTPException):m.resource_require_many(service,1,'widgets',[1,2])

def test_resource_inventory_counts(service):
    assert m.resource_inventory_counts(service,1)[0]['count']==1
