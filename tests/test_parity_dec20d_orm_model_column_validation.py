import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_model_column_validation import validate_attributes
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="validation_items"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_validator_contract():
    assert validate_attributes(Item,{"id":1},allowed=["id"],validators={"id":lambda v:v>0})=={"id":1}
    async def invalid(v):return True
    with pytest.raises(TypeError):validate_attributes(Item,{"id":1},allowed=["id"],validators={"id":invalid})
