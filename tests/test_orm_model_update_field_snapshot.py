import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_model_update_field_snapshot import field_changes
class ChangeItem(Model):
    __tablename__="field_snapshot_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
    secret:Mapped[str]
def test_snapshot():
    db=Database("sqlite://")
    ChangeItem.__table__.create(db.engine)
    with db.transaction() as s:
        row=ChangeItem.create(s,name="old",secret="hidden")
        row.name="new"
        assert field_changes(row,allowed=["name"])=={"name":{"previous_known":True,"previous":"old","current":"new"}}
        with pytest.raises(ValueError):field_changes(row,allowed=["secret"])
