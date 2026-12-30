from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model


class BetaChunkRecord(Model):
    __tablename__="beta_chunk_record"
    id:Mapped[int]=mapped_column(primary_key=True)


def test_chunked_queries_preserve_scope_and_keyset_order():
    db=Database("sqlite://")
    model=BetaChunkRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([model(id=i) for i in (8,2,6,4,10)])
            session.flush()
            query=model.query(session).filter(model.id>2,model.id<10).reorder("id",descending=True)
            assert [[row.id for row in batch] for batch in query.chunks(2)]==[[4,6],[8]]
            assert [row.id for row in query.lazy(2)]==[4,6,8]
            assert list(model.query(session).filter(model.id<0).chunks(2))==[]
    finally:
        db.dispose()
