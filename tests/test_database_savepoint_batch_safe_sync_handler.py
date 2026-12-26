import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,Session
from pyweb.database_transaction_savepoint_batch import process_batch

class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="batch_rollback_items"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_batch_rollback_and_sync_contract():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        with session.begin():
            async def wrong(s,item):return item
            with pytest.raises(TypeError):process_batch(session,[1],wrong)
            assert process_batch(session,[1,1,2],lambda s,k:s.add(Item(id=k)))==[
                {"index":0,"accepted":True},{"index":1,"accepted":False},{"index":2,"accepted":True}]
            session.rollback()
        assert session.scalars(select(Item)).all()==[]
    engine.dispose()
