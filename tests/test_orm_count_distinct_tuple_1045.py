import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.query_extensions import count_distinct_rows

class Distinct1045(Model):
    __tablename__="distinct_1045"
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[int]=mapped_column()
    value:Mapped[int]=mapped_column()

def test_distinct_combinations():
    db=Database("sqlite:///:memory:")
    Distinct1045.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Distinct1045(category=1,value=2),Distinct1045(category=1,value=2),Distinct1045(category=1,value=3),Distinct1045(category=2,value=3)])
        s.flush()
        q=Distinct1045.query(s)
        assert count_distinct_rows(q,["category","value"])==3
        assert count_distinct_rows(q.where("category",1),["value"])==2
        with pytest.raises(ValueError):count_distinct_rows(q,["category","category"])
    db.engine.dispose()
