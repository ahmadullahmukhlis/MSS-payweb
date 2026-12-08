from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_union_records import union_records
class UnionItem(Model):
    __tablename__="union_records_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
def test_union():
    db=Database("sqlite://")
    UnionItem.__table__.create(db.engine)
    with db.transaction() as s:
        UnionItem.create(s,name="a")
        q=UnionItem.query(s)
        assert union_records(q,q,"name")==[{"name":"a"}]
        assert len(union_records(q,q,"name",distinct=False))==2
