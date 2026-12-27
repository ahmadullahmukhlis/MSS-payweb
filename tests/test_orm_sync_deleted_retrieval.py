import pytest
from sqlalchemy import Integer,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model,SoftDeletes

class SyncDeletedLookup(Model,SoftDeletes):
    __tablename__="orm_sync_deleted_lookup"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

def test_deleted_retrieval():
    engine=create_engine("sqlite://")
    try:
        SyncDeletedLookup.__table__.create(engine)
        with Session(engine) as s:
            a,b=SyncDeletedLookup(id=1),SyncDeletedLookup(id=2)
            s.add_all([a,b]);s.flush()
            a.delete(s)
            q=SyncDeletedLookup.query(s)
            assert q.count_trashed()==1
            assert [r.id for r in q.get_trashed()]==[1]
            assert q.find_trashed(1) is a
            assert q.find_trashed(2) is None
            assert q.trashed_exists()
            assert not q.where_key(2).trashed_exists()
            assert q.count()==1
            with pytest.raises(ValueError):q.get_trashed(maximum=0)
    finally:engine.dispose()
