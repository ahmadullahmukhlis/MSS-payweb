from pyweb.orm_model_column_validation import *
from sqlalchemy import Integer,String
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
class Base(DeclarativeBase): pass
class Item(Base):
    __tablename__="item"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    name:Mapped[str]=mapped_column(String(10))
    note:Mapped[str|None]=mapped_column(String,nullable=True)

def test_model_column_contract():
    assert model_column_contract(Item)["name"]["length"]==10

def test_model_writable_fields():
    assert model_writable_fields(Item)==("name","note")

def test_model_require_field_types():
    assert model_require_field_types(Item,{"name":"a"},allowed=["name"])=={"name":"a"}

def test_model_validate_writable():
    assert model_validate_writable(Item,{"note":None})=={"note":None}

def test_model_validation_errors():
    assert model_validation_errors(Item,{"name":None},allowed=["name"])=={"name":"invalid"}

def test_model_validate_batch():
    assert model_validate_batch(Item,[{"name":"a"}],allowed=["name"])==({"name":"a"},)

def test_model_validate_defaults():
    assert model_validate_defaults(Item,{},{"name":"a"},allowed=["name"])=={"name":"a"}

def test_model_validate_transform():
    assert model_validate_transform(Item,{"name":"a"},{"name":str.upper},allowed=["name"])=={"name":"A"}

def test_model_validate_authorized():
    assert model_validate_authorized(Item,{"name":"a"},actor="u",authorize=lambda *a:True,allowed=["name"])=={"name":"a"}

def test_model_validation_report():
    assert model_validation_report(Item,{"name":"a"},allowed=["name"])["valid"]
