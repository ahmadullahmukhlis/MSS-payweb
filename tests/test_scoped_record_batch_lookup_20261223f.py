import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, Mapped, mapped_column
from pyweb.database import Model
from pyweb import orm_scoped_existence_contract as m
class ScopeWidget20261223(Model):
    __tablename__="scope_widget_20261223"
    tenant: Mapped[int]=mapped_column(primary_key=True)
    code: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]
@pytest.fixture
def query():
    e=create_engine("sqlite://")
    ScopeWidget20261223.__table__.create(e)
    with Session(e) as s:
        s.add_all([ScopeWidget20261223(tenant=1,code=1,name="a"),ScopeWidget20261223(tenant=1,code=2,name="b"),ScopeWidget20261223(tenant=2,code=1,name="c")])
        s.flush()
        yield ScopeWidget20261223.query(s).filter(ScopeWidget20261223.tenant==1)
    e.dispose()

from sqlalchemy import select

def test_scope_identity(query):
    assert m.scope_identity(query,(1,1))==(1,1)

def test_scope_identity_set(query):
    assert m.scope_identity_set(query,[(1,1),(1,1)])==((1,1),)

def test_scope_key_select(query):
    assert len(query.session.execute(m.scope_key_select(query)).all())==2

def test_scope_lookup_many(query):
    assert set(m.scope_lookup_many(query,[(1,1),(2,1)]))=={(1,1)}

def test_scope_find_ordered(query):
    assert [r.code for r in m.scope_find_ordered(query,[(1,2),(1,1)])]==[2,1]

def test_scope_require_many(query):
    with pytest.raises(LookupError): m.scope_require_many(query,[(1,1),(2,1)])

def test_scope_missing(query):
    assert m.scope_missing(query,[(1,1),(2,1)])==[(2,1)]

def test_scope_contains_all(query):
    assert not m.scope_contains_all(query,[(2,1)])

def test_scope_contains_any(query):
    assert m.scope_contains_any(query,[(2,1),(1,1)])

def test_scope_project_many(query):
    assert m.scope_project_many(query,[(1,1)],['name'])==[{'name':'a'}]
