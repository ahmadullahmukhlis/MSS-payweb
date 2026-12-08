import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_locking_read import lock_rows
class LockReadItem(Model):
    __tablename__="lock_read_items_test"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_lock_guards():
    db=Database("sqlite://")
    with db.transaction() as s:
        with pytest.raises(ValueError):lock_rows(LockReadItem.query(s),nowait=True,skip_locked=True)
        with pytest.raises(NotImplementedError):lock_rows(LockReadItem.query(s))
