import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_optimistic_versioning import update_versioned
class Row(Model):
    __tablename__='b57_versions'
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]=mapped_column(default=0)
    name:Mapped[str]
    note:Mapped[str|None]
@pytest.fixture
def s():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:Row.create(s,id=1,name='old');yield s
    d.engine.dispose()
def put(s,version=0,changes=None,**kw):
    return update_versioned(s,Row,1,version,{'name':'new'} if changes is None else changes,allowed=['name','note'],**kw)

def test_contract_1(s):
    assert put(s)

def test_contract_2(s):
    assert put(s) and not put(s)

def test_contract_3(s):
    assert put(s,max_version=1)

def test_contract_4(s):
    with pytest.raises(ValueError):put(s,version=1,max_version=1)

def test_contract_5(s):
    with pytest.raises(ValueError):put(s,version=True)

def test_contract_6(s):
    with pytest.raises(ValueError):put(s,changes={'name':None})

def test_contract_7(s):
    assert put(s,changes={'note':None})

def test_contract_8(s):
    with pytest.raises(ValueError):put(s,changes={'id':2})

def test_contract_9(s):
    with pytest.raises(ValueError):put(s,version_column='name')

def test_contract_10(s):
    with pytest.raises(ValueError):put(s,max_version=True)
