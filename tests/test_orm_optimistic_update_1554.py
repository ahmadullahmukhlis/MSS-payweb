import pytest
from sqlalchemy import create_engine,Column,Integer,String
from sqlalchemy.orm import declarative_base,Session
from pyweb.orm_optimistic_update import optimistic_update,ConcurrentUpdateError
Base=declarative_base()
class Item(Base):
    __tablename__="items"
    id=Column(Integer,primary_key=True)
    version=Column(Integer,nullable=False)
    name=Column(String)
def test_update():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as s:
        s.add(Item(id=1,version=0,name="a"))
        s.commit()
        assert optimistic_update(s,Item,{"id":1},0,{"name":"b"})==1
        s.commit()
        assert s.get(Item,1).name=="b"
        assert s.get(Item,1).version==1
        with pytest.raises(ConcurrentUpdateError): optimistic_update(s,Item,{"id":1},0,{"name":"c"})
        s.rollback()
        with pytest.raises(ValueError): optimistic_update(s,Item,{"id":1},1,{"version":3})
