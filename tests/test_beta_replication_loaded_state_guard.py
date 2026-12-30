import pytest
from sqlalchemy import event
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.model_lifecycle import replicate


class BetaReplicationLoadedRow(Model):
    __tablename__="beta_replication_loaded_row"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]


def test_replication_never_loads_expired_fields():
    db=Database("sqlite://")
    model=BetaReplicationLoadedRow
    try:
        model.__table__.create(db.engine)
        with db.transaction() as session:
            row=model(id=1,name="Ada")
            session.add(row)
            session.flush()
            session.expire(row,["name"])
            def unexpected(*args):pytest.fail("replication issued SQL")
            event.listen(db.engine,"before_cursor_execute",unexpected)
            try:
                with pytest.raises(ValueError,match="Replication field is not loaded"):
                    replicate(row,allowed=["name"])
                copy=replicate(row,allowed=["name"],overrides={"name":"Bob"})
                assert copy.name=="Bob"
                assert copy.id is None
            finally:event.remove(db.engine,"before_cursor_execute",unexpected)
    finally:db.dispose()
