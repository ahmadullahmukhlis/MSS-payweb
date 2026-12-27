from datetime import datetime,timezone,timedelta
import pytest
from sqlalchemy import Integer,create_engine
from sqlalchemy.orm import Mapped,mapped_column,Session
from pyweb.database import Model,Timestamps

class TouchRecord(Model,Timestamps):
    __tablename__="orm_touch_record"
    id:Mapped[int]=mapped_column(Integer,primary_key=True)

def test_touch():
    engine=create_engine("sqlite://")
    try:
        TouchRecord.__table__.create(engine)
        with Session(engine) as s:
            row=TouchRecord(id=1)
            s.add(row);s.flush()
            created=row.created_at
            stamp=datetime(2025,1,2,12,tzinfo=timezone(timedelta(hours=4)))
            assert row.touch(s,at=stamp) is row
            assert row.updated_at==stamp.astimezone(timezone.utc)
            assert row.created_at==created
            with pytest.raises(ValueError):row.touch(s,at=datetime(2025,1,1))
            with pytest.raises(ValueError):TouchRecord(id=2).touch(s)
            s.refresh(row)
            assert row.updated_at.replace(tzinfo=timezone.utc)==stamp.astimezone(timezone.utc)
    finally:engine.dispose()
