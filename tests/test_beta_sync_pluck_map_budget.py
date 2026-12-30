import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model,Query


class BetaBoundedMapRecord(Model):
    __tablename__="beta_bounded_map_record"
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]


def test_map_budget_rejects_invalid_and_excess_results():
    for maximum in (True,0,10001):
        with pytest.raises(ValueError,match="Invalid projection budget"):
            Query.pluck_map(object(),"name","id",maximum=maximum)
    db=Database("sqlite://")
    try:
        BetaBoundedMapRecord.__table__.create(db.engine)
        with db.transaction() as session:
            session.add_all([BetaBoundedMapRecord(id=1,name="Ada"),BetaBoundedMapRecord(id=2,name="Bob")])
            session.flush()
            query=BetaBoundedMapRecord.query(session).reorder("id")
            assert query.pluck_map("name","id",maximum=2)=={1:"Ada",2:"Bob"}
            with pytest.raises(ValueError,match="Projection budget exceeded"):
                query.pluck_map("name","id",maximum=1)
            assert query.limit(1).pluck_map("name","id",maximum=1)=={1:"Ada"}
            assert query.limit(0).pluck_map("name","id",maximum=1)=={}
    finally:db.dispose()
