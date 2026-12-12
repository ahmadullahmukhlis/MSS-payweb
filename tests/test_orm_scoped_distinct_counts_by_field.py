from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_scoped_distinct_counts_by_field import distinct_counts
class DistinctItem(Model):
    __tablename__="distinct_field_test_item"
    id:Mapped[int]=mapped_column(primary_key=True)
    owner:Mapped[int]
    label:Mapped[str]
def test_counts():
    db=Database("sqlite://")
    DistinctItem.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([DistinctItem(id=1,owner=1,label="a"),DistinctItem(id=2,owner=1,label="a"),DistinctItem(id=3,owner=2,label="b")])
        s.flush()
        assert distinct_counts(DistinctItem.query(s).where("owner",1),["id","label"])=={"id":2,"label":1}
