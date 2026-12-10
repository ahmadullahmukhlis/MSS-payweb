from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from pyweb.database import Database
from pyweb.database_orm_optimistic_version_update import versioned_update
class Base(DeclarativeBase):pass
class Item(Base):
    __tablename__="version_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    version:Mapped[int]
    name:Mapped[str]
def test_version():
    db=Database("sqlite://")
    Base.metadata.create_all(db.engine)
    with db.transaction() as s:
        s.add(Item(id=1,version=0,name="old"))
        s.flush()
        assert versioned_update(s,Item,1,0,{"name":"new"},allowed=["name"])
        assert not versioned_update(s,Item,1,0,{"name":"stale"},allowed=["name"])
    with db.transaction() as s:assert s.get(Item,1).name=="new"
