from pyweb import database_orm_optimistic_version_update as m
import pytest
from sqlalchemy import create_engine,Integer,String
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__='items'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    version:Mapped[int]=mapped_column(Integer)
    name:Mapped[str]=mapped_column(String)
@pytest.fixture
def s():
    engine=create_engine('sqlite://')
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            session.add(Item(id=1,version=0,name='old'));session.flush()
            yield session
    finally: engine.dispose()

def test_parse_version_etag(s):
    assert m.parse_version_etag('"v0"')==0

def test_version_if_match(s):
    assert m.version_if_match(['"v0"'])==0

def test_version_current_etag(s):
    assert m.version_current_etag(s,Item,1)=='"v0"'

def test_version_require_match(s):
    assert m.version_require_match(s,Item,1,'"v0"')==0

def test_version_update_if_match(s):
    assert m.version_update_if_match(s,Item,1,'"v0"',{'name':'new'},allowed=['name'])=='"v1"'

def test_version_http_precondition(s):
    assert m.version_http_precondition(['"v0"'])==0

def test_version_http_update(s):
    assert m.version_http_update(s,Item,1,['"v0"'],{'name':'new'},allowed=['name'])=='"v1"'

def test_version_response_tag(s):
    assert _response().headers['etag']=='"v0"'

def test_version_batch_tags(s):
    assert m.version_batch_tags([(1,2)])=={1:'"v2"'}

def test_version_batch_if_match(s):
    assert m.version_batch_if_match(s,Item,[{'identity':1,'etag':'"v0"','values':{'name':'new'}}],allowed=['name'])=={1:'"v1"'}

def _response():
    from starlette.responses import Response
    return m.version_response_tag(Response(),0)
def test_weak_tag_rejected():
    with pytest.raises(ValueError): m.parse_version_etag('W/"v0"')
