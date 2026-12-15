import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model

class Compare949(Model):
    __tablename__="compare_949"
    id:Mapped[int]=mapped_column(primary_key=True)
    left_value:Mapped[int]=mapped_column()
    right_value:Mapped[int]=mapped_column()

def test_column_comparison_aliases():
    db=Database("sqlite:///:memory:")
    Compare949.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Compare949(left_value=1,right_value=1),Compare949(left_value=2,right_value=3)])
        s.flush()
        q=Compare949.query(s)
        for op in ("=","==","!=","<>"):
            assert q.where_column("left_value",op,"right_value").count()==1
        with pytest.raises(ValueError):q.where_column("left_value",[],"right_value")
    db.engine.dispose()
