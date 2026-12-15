from datetime import date,datetime
from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model

class FinalDayRecord(Model):
    __tablename__="final_calendar_day_925"
    id:Mapped[int]=mapped_column(primary_key=True)
    stamp:Mapped[datetime]=mapped_column(DateTime)

def test_final_calendar_day():
    db=Database("sqlite:///:memory:")
    FinalDayRecord.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([FinalDayRecord(stamp=datetime.max),FinalDayRecord(stamp=datetime(9999,12,30))])
        s.flush()
        assert FinalDayRecord.query(s).where_date("stamp",date.max).count()==1
    db.engine.dispose()
