import pytest
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Database,Model
from pyweb.orm_query_tap import compose
class Row(Model):
    __tablename__='b57_compose'
    id:Mapped[int]=mapped_column(primary_key=True)
class Other(Model):
    __tablename__='b57_compose_other'
    id:Mapped[int]=mapped_column(primary_key=True)
@pytest.fixture
def q():
    d=Database('sqlite://');Row.__table__.create(d.engine)
    with d.transaction() as s:
        for i in range(1,4):Row.create(s,id=i)
        yield Row.query(s)
    d.engine.dispose()

def test_contract_1(q):
    assert compose(q) is q

def test_contract_2(q):
    assert compose(q,lambda x:x.where('id',1)).count()==1

def test_contract_3(q):
    assert compose(q,lambda x:x.filter(Row.id>1),lambda x:x.filter(Row.id<3)).count()==1

def test_contract_4(q):
    seen=[];r=compose(q,lambda x:x.where('id',1),observe=lambda i,x:seen.append((i,x)));assert seen==[(0,r)]

def test_contract_5(q):
    seen=[];compose(q,lambda x:x,lambda x:x,observe=lambda i,x:seen.append(i));assert seen==[0,1]

def test_contract_6(q):
    with pytest.raises(ValueError):compose(q,lambda x:Other.query(x.session))

def test_contract_7(q):
    with pytest.raises(ValueError):
        with Session(q.session.get_bind()) as s:compose(q,lambda x:Row.query(s))

def test_contract_8(q):
    with pytest.raises(ValueError):compose(q,lambda x:None)

def test_contract_9(q):
    seen=[]
    with pytest.raises(TypeError):compose(q,lambda x:seen.append(1),None)
    assert seen==[]

def test_contract_10(q):
    with pytest.raises(TypeError):compose(q,observe=1)
