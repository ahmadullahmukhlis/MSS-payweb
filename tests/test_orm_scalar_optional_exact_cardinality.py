from types import SimpleNamespace
import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.orm_query_scalar_subquery import scalar_optional_one

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="scalar_optional_value"
    id:Mapped[int]=mapped_column(primary_key=True)
    value:Mapped[int|None]

def test_optional_scalar():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([Item(id=1,value=None),Item(id=2,value=2)])
        session.flush()
        def query(stmt):return SimpleNamespace(model=Item,session=session,_select=lambda:stmt)
        assert scalar_optional_one(query(select(Item).where(Item.id==1)),"value",default=9) is None
        assert scalar_optional_one(query(select(Item).where(Item.id==3)),"value",default=9)==9
        with pytest.raises(LookupError):scalar_optional_one(query(select(Item)),"value")
    engine.dispose()
