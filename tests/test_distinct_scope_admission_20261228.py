import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from types import SimpleNamespace
from pyweb import orm_query_distinct_values as m

class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__="distinct_scope_admission"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str|None]
    secret:Mapped[str]

@pytest.fixture
def query():
    engine=create_engine("sqlite://");Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add_all([Row(id=i,category=v,secret="private") for i,v in enumerate(["a","a","b",None],1)])
        s.flush()
        yield SimpleNamespace(model=Row,session=s,_select=lambda:select(Row).order_by(Row.id))
    engine.dispose()

def test_distinct_after_original_window(query):
    stmt=query._select().limit(2)
    assert query.session.scalars(m.distinct_values(stmt,[Row.category])).all()==["a"]
    assert query.session.scalars(m.distinct_values(query._select().offset(2).limit(1),[Row.category])).all()==["b"]

def test_field_admission(query):
    for fields in ([[]],["secret"],["category","category"]):
        with pytest.raises(ValueError):m.distinct_projection(query,fields)

def test_authorization_cannot_mutate_selected_fields(query):
    fields=["category"]
    def authorize(actor,field):
        fields.append("id");return True
    assert m.distinct_scoped_authorized(query,fields,actor=1,authorize=authorize)==({"category":"a"},{"category":"b"},{"category":None})

def test_nonnull_budget_and_scope(query):
    assert len(m.distinct_nonnull_records(query,["category"]))==2
    with pytest.raises(ValueError):m.distinct_nonnull_records(query,["category"],maximum=1)

def test_inventory_budget_and_unique_diff():
    with pytest.raises(ValueError):m.distinct_tuple_inventory([{"x":1},{"x":2}],["x"],maximum=1)
    assert m.distinct_inventory_diff([], [{"x":[1]},{"x":[1]}],["x"])=={"added":(([1],),),"removed":()}
