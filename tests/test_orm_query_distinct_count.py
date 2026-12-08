from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_distinct_count import distinct_count
class DistinctItem(Model):
    __tablename__="distinct_count_items_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str|None]
def test_count():
    db=Database("sqlite://")
    DistinctItem.__table__.create(db.engine)
    with db.transaction() as s:
        for value in ["x","x",None]:DistinctItem.create(s,name=value)
        q=DistinctItem.query(s)
        assert distinct_count(q,"name")==1
        assert distinct_count(q,"name",include_null=True)==2
