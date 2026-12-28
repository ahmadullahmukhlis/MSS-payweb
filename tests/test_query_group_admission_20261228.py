import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb import orm_query_tap as m
class Item(Model):
    __tablename__="query_group_admission"
    id:Mapped[int]=mapped_column(primary_key=True)
@pytest.fixture
def query():
    db=Database("sqlite://");Item.__table__.create(db.engine)
    with db.transaction() as s:
        for i in range(1,4):Item.create(s,id=i)
        yield Item.query(s)
    db.engine.dispose()

def test_group_preflight(query):
    def fn(*args):pytest.fail("predicate must not run")
    with pytest.raises(ValueError):m.query_registry_compose(query,{"x":fn},[("all",{"x":1}),("bad",{"x":2})])

def test_group_budget(query):
    registry={f"x{i}":lambda *_:pytest.fail("predicate must not run") for i in range(32)}
    with pytest.raises(ValueError):m.query_registry_compose(query,registry,[("all",dict.fromkeys(registry,1))]*4)

def test_authorized_groups(query):
    registry={"lo":lambda model,v:model.id>=v,"hi":lambda model,v:model.id<=v}
    groups=[("all",{"lo":2}),("all",{"hi":2})]
    with pytest.raises(PermissionError):m.query_registry_compose_authorized(query,registry,groups,actor=1,authorize=lambda a,n:n=="lo")
    assert m.query_registry_compose_authorized(query,registry,groups,actor=1,authorize=lambda *_:True).count()==1

def test_snapshot():
    value=[1]
    rows=m.predicate_selection({"x":lambda *_:None},{"x":value})
    value.append(2)
    assert rows[0][2]==[1]

def test_async_transform_preflight(query):
    async def transform(q):return q
    with pytest.raises(TypeError):m.compose(query,lambda q:pytest.fail("must preflight"),transform)
