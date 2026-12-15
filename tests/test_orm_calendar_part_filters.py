from datetime import date
import pytest
from sqlalchemy import Date
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model

class CalendarFilterRecord(Model):
    __tablename__="calendar_filter_records_913"
    id:Mapped[int]=mapped_column(primary_key=True)
    published:Mapped[date]=mapped_column(Date)

def test_calendar_filters():
    db=Database("sqlite:///:memory:")
    CalendarFilterRecord.__table__.create(db.engine)
    with db.transaction() as session:
        for value in (date(2025,12,15),date(2026,12,15),date(2026,11,15),date(2026,12,1)):
            session.add(CalendarFilterRecord(published=value))
        session.flush()
        q=CalendarFilterRecord.query(session)
        assert q.where_month("published",12).count()==3
        assert q.where_day("published",15).count()==3
        assert q.where_month("published",12).where_day("published",15).count()==2
        with pytest.raises(ValueError):q.where_month("published",True)
        with pytest.raises(ValueError):q.where_day("published",32)
    db.engine.dispose()
