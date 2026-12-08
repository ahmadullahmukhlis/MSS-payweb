from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_optimistic_versioning import update_versioned

class VersionExample(Model):
    __tablename__="test_versioned_update"
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]=mapped_column(default=0)
    name:Mapped[str]=mapped_column()

def test_conflict():
    db=Database("sqlite://")
    VersionExample.__table__.create(db.engine)
    with db.transaction() as s:
        row=VersionExample.create(s,name="a")
        assert update_versioned(s,VersionExample,row.id,0,{"name":"b"},allowed={"name"})
        assert not update_versioned(s,VersionExample,row.id,0,{"name":"c"},allowed={"name"})
        s.refresh(row)
        assert (row.name,row.version)==("b",1)
