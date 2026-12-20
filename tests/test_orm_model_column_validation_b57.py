import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_model_column_validation import validate_attributes
class Base(DeclarativeBase):pass
class Row(Base):
    __tablename__='b57_validation'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    note:Mapped[str|None]
def check(v,**kw):return validate_attributes(Row,v,allowed=['name','note'],**kw)

def test_contract_1():
    assert check({'name':'x'},required=['name'])=={'name':'x'}

def test_contract_2():
    assert check({'note':None})=={'note':None}

def test_contract_3():
    with pytest.raises(ValueError):check({'name':None})

def test_contract_4():
    with pytest.raises(ValueError):check({},required=['name'])

def test_contract_5():
    assert check({'name':'x'},validators={'name':lambda v:len(v)==1})=={'name':'x'}

def test_contract_6():
    with pytest.raises(ValueError):check({'name':'xx'},validators={'name':lambda v:len(v)==1})

def test_contract_7():
    with pytest.raises(ValueError):check({'name':'x'},validators={'name':lambda v:1})

def test_contract_8():
    with pytest.raises(ValueError):check({},validators={'id':lambda v:True})

def test_contract_9():
    with pytest.raises(ValueError):check({},validators={'name':1})

def test_contract_10():
    v={'name':'x'};assert check(v) is not v
