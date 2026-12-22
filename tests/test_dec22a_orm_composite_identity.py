import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_composite_identity import *
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="composite_dec22a"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
@pytest.fixture
def db():
    e=create_engine("sqlite://");Base.metadata.create_all(e)
    with Session(e) as s,s.begin():
        s.add_all([Item(tenant=1,id=2,name="old"),Item(tenant=2,id=2,name="other")]);s.flush();yield s
    e.dispose()
K={"tenant":1,"id":2}
def test_columns():assert identity_model_columns(Item)[0].fields==("tenant","id")
def test_values():
    with pytest.raises(ValueError):identity_update_values(Item,{"id":3},allowed=["id"])
def test_select(db):assert identity_select_one(db,Item,K).name=="old"
def test_require(db):
    with pytest.raises(LookupError):identity_require_one(db,Item,K,predicates=[Item.tenant==2])
def test_update(db):assert identity_update_one(db,Item,K,{"name":"new"},allowed=["name"])
def test_delete(db):
    assert identity_delete_one(db,Item,K)
    assert identity_select_one(db,Item,{"tenant":2,"id":2}) is not None
def test_batch(db):
    with pytest.raises(LookupError):identity_update_batch(db,Item,[(K,{"name":"new"}),({"tenant":1,"id":9},{"name":"new"})],allowed=["name"])
    assert identity_select_one(db,Item,K).name=="old"
def test_authorized(db):
    with pytest.raises(PermissionError):identity_authorized_update(db,Item,K,{"name":"new"},actor=None,authorize=lambda *_:True,allowed=["name"])
def test_many(db):assert tuple(identity_select_many(db,Item,[K]))==((1,2),)
def test_require_many(db):
    with pytest.raises(LookupError):identity_require_many(db,Item,[{"tenant":1,"id":9}])
