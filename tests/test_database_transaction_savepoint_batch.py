from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.database_transaction_savepoint_batch import process_batch
class Sample(Model):
    __tablename__="savepoint_batch_sample"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_batch():
    db=Database("sqlite://")
    Sample.__table__.create(db.engine)
    with db.transaction() as s:
        result=process_batch(s,[1,1,2],lambda s,i:s.add(Sample(id=i)))
        assert [r["accepted"] for r in result]==[True,False,True]
        assert Sample.query(s).count()==2
