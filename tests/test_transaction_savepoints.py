from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.transaction_savepoints import attempt

class SavepointExample(Model):
    __tablename__="test_savepoint_example"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]=mapped_column(unique=True)

def test_recover_and_continue():
    db=Database("sqlite://")
    SavepointExample.__table__.create(db.engine)
    with db.transaction() as s:
        SavepointExample.create(s,name="first")
        assert attempt(s,lambda s:SavepointExample.create(s,name="first"))==(False,None)
        success,row=attempt(s,lambda s:SavepointExample.create(s,name="second"))
        assert success and row.name=="second"
    with db.transaction() as s:
        assert SavepointExample.query(s).count()==2
