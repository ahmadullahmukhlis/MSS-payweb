from datetime import datetime,date,time
import pytest
from sqlalchemy import DateTime,Integer,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model
from pyweb.orm_async_query import AsyncQuery

class TemporalOrderRecord(Model):
    __tablename__='async_temporal_order_records'
    id:Mapped[int]=mapped_column(Integer,primary_key=True)
    created_at:Mapped[datetime|None]=mapped_column(DateTime,nullable=True)

@pytest.mark.parametrize('method,args,expected',[
    ('where_year',('created_at',2026),[1]),
    ('where_month',('created_at',12),[1]),
    ('where_day',('created_at',27),[1]),
    ('where_date',('created_at',date(2026,12,27)),[1]),
    ('where_time',('created_at',time(9,30)),[1]),
    ('latest',(),[1,2,3]),
    ('oldest',(),[3,2,1]),
    ('order_by_nulls',('created_at',),[2,1,3]),
    ('reorder_many',([('id',True)],),[3,2,1]),
    ('where_modulo',('id',2,1),[1,3]),
])
def test_temporal_order(method,args,expected):
    engine=create_engine('sqlite://')
    try:
        TemporalOrderRecord.__table__.create(engine)
        with Session(engine) as s:
            s.add_all([TemporalOrderRecord(id=1,created_at=datetime(2026,12,27,9,30)),TemporalOrderRecord(id=2,created_at=datetime(2025,1,1)),TemporalOrderRecord(id=3)])
            s.flush()
            q=getattr(AsyncQuery(TemporalOrderRecord,None),method)(*args)
            assert [r.id for r in s.scalars(q.statement)]==expected
    finally:engine.dispose()
