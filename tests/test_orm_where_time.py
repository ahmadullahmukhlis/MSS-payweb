from datetime import datetime,time
from sqlalchemy import DateTime
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
import pytest

class TimeRecord949(Model):
    __tablename__="time_record_949"
    id:Mapped[int]=mapped_column(primary_key=True)
    stamp:Mapped[datetime]=mapped_column(DateTime)

def test_time_filter():
    db=Database("sqlite:///:memory:")
    TimeRecord949.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([TimeRecord949(stamp=datetime(2026,1,1,9,30)),TimeRecord949(stamp=datetime(2026,1,2,9,30)),TimeRecord949(stamp=datetime(2026,1,1,10,30))])
        s.flush()
        assert TimeRecord949.query(s).where_time("stamp",time(9,30)).count()==2
        with pytest.raises(ValueError):TimeRecord949.query(s).where_time("stamp",time(9,30,0,1))
    db.engine.dispose()
