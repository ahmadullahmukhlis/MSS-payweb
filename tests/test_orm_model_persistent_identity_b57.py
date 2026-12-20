import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_model_persistent_identity import persistent_identity as identity,same_identity as same
class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__='b57_identity'
    id:Mapped[int]=mapped_column(primary_key=True)
@pytest.fixture
def pair():
    e=create_engine('sqlite://');Base.metadata.create_all(e)
    with Session(e) as s:
        s.add(Row(id=1));s.commit()
    with Session(e) as a,Session(e) as b:yield a,b
    e.dispose()

def test_contract_1(pair):
    a,b=pair;assert identity(a.get(Row,1))==(1,)

def test_contract_2(pair):
    a,b=pair;assert same(a.get(Row,1),b.get(Row,1))

def test_contract_3(pair):
    a,b=pair;assert not same(a.get(Row,1),b.get(Row,1),same_session=True)

def test_contract_4(pair):
    a,b=pair;r=a.get(Row,1);assert same(r,r,same_session=True)

def test_contract_5(pair):
    a,b=pair;r=a.get(Row,1);a.expunge(r)
    with pytest.raises(ValueError):identity(r)

def test_contract_6(pair):
    a,b=pair;r=a.get(Row,1);a.expunge(r);assert identity(r,allow_detached=True)==(1,)

def test_contract_7(pair):
    a,b=pair;r=a.get(Row,1);a.expunge(r);assert same(r,b.get(Row,1),allow_detached=True)

def test_contract_8(pair):
    a,b=pair;r=a.get(Row,1);a.expunge(r);assert not same(r,r,allow_detached=True,same_session=True)

def test_contract_9(pair):
    with pytest.raises(ValueError):identity(Row(id=1),allow_detached=True)

def test_contract_10(pair):
    with pytest.raises(ValueError):same(Row(),Row(),same_session=1)
