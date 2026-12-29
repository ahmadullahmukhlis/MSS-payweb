import pytest
from sqlalchemy import true
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model,Query


class BetaPredicateRecord(Model):
    __tablename__="beta_predicate_record"
    id:Mapped[int]=mapped_column(primary_key=True)


def test_or_predicate_budget_is_checked_before_query_access():
    for predicates in ((),(true(),)*101):
        with pytest.raises(ValueError,match="Expected predicates"):
            Query.where_any(object(),*predicates)


def test_or_predicates_and_resource_page():
    db=Database("sqlite://")
    model=BetaPredicateRecord
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([model(id=3),model(id=1),model(id=2)])
            session.flush()
            query=model.query(session).where_any(model.id==1,model.id==3)
            assert query.count()==2
            page=query.resource_page(1,1,fields=["id"])
            assert page["data"]==[{"id":1}]
            assert page["total"]==2
            assert page["has_more"] is True
    finally:
        db.dispose()
