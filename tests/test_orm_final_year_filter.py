from datetime import date,datetime
from sqlalchemy import Date,DateTime
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Model,Database

class FinalYear937(Model):
    __tablename__="final_year_937"
    id:Mapped[int]=mapped_column(primary_key=True)
    day:Mapped[date]=mapped_column(Date)
    stamp:Mapped[datetime]=mapped_column(DateTime)

def test_final_year_includes_endpoints():
    db=Database("sqlite:///:memory:")
    FinalYear937.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([FinalYear937(day=date.max,stamp=datetime.max),FinalYear937(day=date(9998,12,31),stamp=datetime(9998,12,31))])
        s.flush()
        assert FinalYear937.query(s).where_year("day",9999).count()==1
        assert FinalYear937.query(s).where_year("stamp",9999).count()==1
    db.engine.dispose()
