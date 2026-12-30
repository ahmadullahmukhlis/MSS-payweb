from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_tools import upsert


class BetaUpsertSnapshotRow(Model):
    __tablename__="beta_upsert_snapshot_row"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]


def test_upsert_snapshots_rows_before_consuming_field_generator():
    db=Database("sqlite://")
    model=BetaUpsertSnapshotRow
    try:
        model.__table__.create(db.engine)
        with db.transaction() as session:
            source=[{"id":1,"name":"Ada"}]
            def fields():
                source[0]["name"]="changed"
                source.clear()
                yield "name"
            assert upsert(session,model,source,update_fields=fields())==1
            assert session.get(model,1).name=="Ada"
    finally:db.dispose()
