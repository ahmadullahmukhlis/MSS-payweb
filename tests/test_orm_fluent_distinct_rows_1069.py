from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
import pytest

class Distinct1069(Model):
    __tablename__="distinct_1069"
    id:Mapped[int]=mapped_column(primary_key=True)
    group:Mapped[int]=mapped_column()
    category:Mapped[int]=mapped_column()

def test_fluent_distinct_count():
    db=Database("sqlite:///:memory:")
    Distinct1069.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Distinct1069(group=1,category=1),Distinct1069(group=1,category=1),Distinct1069(group=2,category=1)])
        s.flush()
        q=Distinct1069.query(s)
        assert q.count_distinct_rows(["group","category"])==2
        assert q.where("group",1).count_distinct_rows(["category"])==1
        with pytest.raises(ValueError):q.count_distinct_rows([])
    db.engine.dispose()
