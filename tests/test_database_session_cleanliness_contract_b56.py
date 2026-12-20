import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.database import Database
from pyweb.database_session_cleanliness_contract import clean_session,pending_changes
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__='b56_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
@pytest.fixture
def db():
    d=Database('sqlite://');Base.metadata.create_all(d.engine)
    with d.transaction() as s:s.add(Item(id=1,name='old'))
    yield d;d.engine.dispose()

def test_contract_1(db):
    with clean_session(db) as s:assert pending_changes(s)=={'new':0,'dirty':0,'deleted':0}

def test_contract_2(db):
    with pytest.raises(RuntimeError):
        with clean_session(db) as s:s.add(Item(id=2,name='new'))

def test_contract_3(db):
    with clean_session(db) as s:s.add(Item(id=2,name='new'));s.flush()
    with db.transaction() as s:assert s.get(Item,2).name=='new'

def test_contract_4(db):
    with pytest.raises(RuntimeError):
        with clean_session(db) as s:s.get(Item,1).name='changed'

def test_contract_5(db):
    with pytest.raises(RuntimeError):
        with clean_session(db) as s:s.delete(s.get(Item,1))

def test_contract_6(db):
    with clean_session(db,net_only=True) as s:
        row=s.get(Item,1);row.name='old';assert pending_changes(s,net_only=True)['dirty']==0

def test_contract_7(db):
    with pytest.raises(RuntimeError):
        with clean_session(db,net_only=True) as s:s.get(Item,1).name='changed'

def test_contract_8(db):
    with db.transaction() as s:
        s.add(Item(id=2,name='x'));assert pending_changes(s)['new']==1

def test_contract_9(db):
    with pytest.raises(ValueError):
        with clean_session(db,net_only=1):pass

def test_contract_10(db):
    with db.transaction() as s:
        with pytest.raises(ValueError):pending_changes(s,net_only=1)
