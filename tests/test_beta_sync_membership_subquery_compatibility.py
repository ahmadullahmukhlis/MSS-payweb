import pytest
from sqlalchemy import select
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model


class BetaMembershipSubqueryRow(Model):
    __tablename__="beta_membership_subquery_row"
    id:Mapped[int]=mapped_column(primary_key=True)


def test_membership_subqueries_remain_supported():
    db=Database("sqlite://")
    model=BetaMembershipSubqueryRow
    try:
        model.__table__.create(db.engine)
        with db.transaction() as session:
            session.add_all([model(id=1),model(id=2)])
            session.flush()
            query=model.query(session)
            source=select(model.id).where(model.id==2)
            for selected in (source,source.scalar_subquery()):
                assert [row.id for row in query.where_in("id",selected).get()]==[2]
            with pytest.raises(ValueError,match="Expected one membership column"):
                query.where_in("id",select(model.id,model.id))
            with pytest.raises(ValueError,match="Invalid membership values"):
                query.where_in("id",[None])
    finally:db.dispose()
