import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session,Mapped,mapped_column
from pyweb.database import Model
from pyweb.orm_keyset_batches import batches

class BatchExample(Model):
    __tablename__="test_keyset_batch_example"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_batches():
    engine=create_engine("sqlite://")
    BatchExample.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([BatchExample(id=i) for i in range(1,6)])
        session.flush()
        assert [[row.id for row in group] for group in batches(BatchExample,session,size=2,after=1)]==[[2,3],[4,5]]

def test_invalid_size():
    with pytest.raises(ValueError): next(batches(None,None,size=0))
