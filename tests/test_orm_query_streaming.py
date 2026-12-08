from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database
from pyweb.orm_query_streaming import stream
class StreamItem(Model):
    __tablename__="stream_items_test"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]
def test_stream():
    db=Database("sqlite://")
    StreamItem.__table__.create(db.engine)
    with db.transaction() as s:
        StreamItem.create(s,name="a")
        StreamItem.create(s,name="b")
        assert [x.name for x in stream(StreamItem.query(s).where("name","a"),batch_size=1)]==["a"]
