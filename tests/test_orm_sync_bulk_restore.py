import pytest
from sqlalchemy import Integer,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model,SoftDeletes

class RestoreRecord(Model,SoftDeletes):
    __tablename__="orm_bulk_restore_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

class RestorePlain(Model):
    __tablename__="orm_bulk_restore_plain"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

def test_scoped_restore():
    engine=create_engine("sqlite://")
    try:
        RestoreRecord.__table__.create(engine)
        with Session(engine) as session:
            a,b,c=[RestoreRecord(id=i) for i in range(1,4)]
            session.add_all([a,b,c])
            session.flush()
            a.delete(session)
            b.delete(session)
            q=RestoreRecord.query(session)
            assert q.where_key(1).bulk_restore()==1
            assert q.where_key(1).bulk_restore()==0
            assert q.count()==2
            assert q.only_trashed().count()==1
            with pytest.raises(ValueError):q.limit(1).bulk_restore()
            with pytest.raises(ValueError):RestorePlain.query(session).bulk_restore()
            assert q.bulk_restore()==1
            assert q.count()==3
            session.rollback()
    finally:engine.dispose()
