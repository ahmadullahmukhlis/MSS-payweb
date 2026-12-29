import pytest
from sqlalchemy import true
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.query_selection import where_all,where_none


class BetaPredicateGroupRow(Model):
    __tablename__="beta_predicate_group_row"
    id:Mapped[int]=mapped_column(primary_key=True)


@pytest.mark.parametrize("helper",[where_all,where_none])
def test_predicate_group_rejects_invalid_size_before_query(helper):
    for expressions in ((),(true(),)*101):
        with pytest.raises(ValueError,match="Expected predicates"):
            helper(object(),*expressions)


def test_predicate_groups_preserve_boolean_semantics():
    db=Database("sqlite://")
    model=BetaPredicateGroupRow
    model.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            session.add_all([model(id=i) for i in range(1,5)])
            session.flush()
            query=model.query(session)
            assert [r.id for r in query.where_all(model.id>1,model.id<4).reorder("id").get()]==[2,3]
            assert [r.id for r in query.where_none(model.id==1,model.id==4).reorder("id").get()]==[2,3]
    finally:
        db.dispose()
