import pytest
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.orm_optimistic_update import optimistic_update

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="exact_optimistic_identity"
    tenant:Mapped[int]=mapped_column(primary_key=True)
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]
    value:Mapped[int]

def test_partial_identity_rejected():
    for key in ({"tenant":1},{"id":1},{"tenant":1,"id":None},{"tenant":1,"id":2,"value":3}):
        with pytest.raises(ValueError):optimistic_update(None,Item,key,0,{"value":1})
