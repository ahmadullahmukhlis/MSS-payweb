from sqlalchemy import Integer,String,create_engine,update
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model

class ReloadRecord(Model):
    __tablename__="orm_sync_reload_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    label:Mapped[str]=mapped_column(String)

def test_refresh_options():
    engine=create_engine("sqlite://")
    try:
        ReloadRecord.__table__.create(engine)
        with Session(engine) as s:
            row=ReloadRecord(id=1,label="old")
            s.add(row)
            s.flush()
            s.execute(update(ReloadRecord).where(ReloadRecord.id==1).values(label="new").execution_options(synchronize_session=False))
            q=ReloadRecord.query(s).where_key(1)
            assert q.first() is row
            assert row.label=="old"
            assert q.populate_existing().first() is row
            assert row.label=="new"
            pending=ReloadRecord(id=2,label="pending")
            s.add(pending)
            assert ReloadRecord.query(s).where_key(2).without_autoflush().first() is None
            assert pending in s.new
            assert ReloadRecord.query(s).where_key(2).first() is pending
            assert not q.statement.get_execution_options().get("populate_existing")
    finally:engine.dispose()
