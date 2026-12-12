import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_scoped_existence_contract import require_record
class ScopedItem(Model):
    __tablename__="scoped_test_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
def test_scope():
    db=Database("sqlite://")
    ScopedItem.__table__.create(db.engine)
    with db.transaction() as s:
        s.add(ScopedItem(id=1,owner=2))
        s.flush()
        assert require_record(ScopedItem.query(s).where("owner",2),1).id==1
        with pytest.raises(LookupError):require_record(ScopedItem.query(s).where("owner",3),1)
