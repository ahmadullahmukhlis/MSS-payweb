from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.orm_query_correlated_existence import exists_expression
class ExistsSample(Model):
    __tablename__="exists_expression_sample"
    id:Mapped[int]=mapped_column(primary_key=True)
def test_exists():
    db=Database("sqlite://")
    ExistsSample.__table__.create(db.engine)
    with db.transaction() as s:
        assert not s.scalar(select(exists_expression(ExistsSample.query(s))))
        ExistsSample.create(s,id=1)
        assert s.scalar(select(exists_expression(ExistsSample.query(s).where("id",1))))
