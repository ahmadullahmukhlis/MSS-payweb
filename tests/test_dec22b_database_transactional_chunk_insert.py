import pytest
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from contextlib import contextmanager
from pyweb.database_transactional_chunk_insert import *
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="insert_dec22b"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String)
P=insertion_policy(Item,allowed=["name"],required=["name"])
@pytest.fixture
def db():
    engine=create_engine("sqlite://");Base.metadata.create_all(engine)
    with Session(engine) as s,s.begin():yield s
    engine.dispose()
def test_fields():assert insert_return_fields(Item,["id"])==("id",)
def test_statement():assert "RETURNING" in str(insert_return_statement(Item,["id"]))
def test_supported(db):assert insert_return_supported(db)
def test_returning(db):assert insert_returning(db,Item,[{"name":"a"}],P,fields=["name"])==({"name":"a"},)
def test_chunks(db):assert len(insert_returning_chunks(db,Item,[{"name":"a"},{"name":"b"}],P,fields=["id"],chunk_size=1))==2
def test_authorized(db):
    with pytest.raises(PermissionError):insert_returning_authorized(db,Item,[{"name":"a"}],P,fields=["id"],actor=None,authorize=lambda *_:True)
def test_transaction(db):
    class DB:
        @contextmanager
        def transaction(self):yield db
    assert len(insert_returning_transaction(DB(),Item,[{"name":"a"}],P,fields=["id"]))==1
def test_index():assert insert_returning_index([{"id":1}],"id")=={1:{"id":1}}
def test_report():assert insert_returning_report([{"id":1}])["count"]==1
def test_count():
    with pytest.raises(ValueError):insert_returning_require_count([],1)
