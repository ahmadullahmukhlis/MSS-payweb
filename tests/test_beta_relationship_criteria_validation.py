import pytest
from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pyweb.database import Database, Model
from pyweb.relationships import related_predicate, related_loader


class BetaCriteriaParent(Model):
    __tablename__ = "beta_criteria_parent"
    id: Mapped[int] = mapped_column(primary_key=True)
    children: Mapped[list["BetaCriteriaChild"]] = relationship()


class BetaCriteriaChild(Model):
    __tablename__ = "beta_criteria_child"
    id: Mapped[int] = mapped_column(primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("beta_criteria_parent.id"))
    name: Mapped[str]


@pytest.mark.parametrize("builder", [related_predicate, related_loader])
def test_malformed_relationship_criteria(builder):
    for invalid in (None, "raw sql", {"name": "a"}, [BetaCriteriaChild.name == "a"] * 33):
        with pytest.raises(ValueError, match="Invalid relationship criteria"):
            builder(BetaCriteriaParent, "children", invalid)
    with pytest.raises(TypeError, match="Expected SQL predicate"):
        builder(BetaCriteriaParent, "children", ["raw sql"])


def test_valid_relationship_filter_and_loader():
    db = Database("sqlite://")
    try:
        Model.metadata.create_all(db.engine, tables=[BetaCriteriaParent.__table__, BetaCriteriaChild.__table__])
        with db.transaction() as session:
            session.add(BetaCriteriaParent(id=1))
            session.flush()
            session.add_all([BetaCriteriaChild(parent_id=1, name="a"), BetaCriteriaChild(parent_id=1, name="b")])
            session.flush()
            query = BetaCriteriaParent.query(session).where_has("children", BetaCriteriaChild.name == "a")
            assert query.count() == 1
            row = query.with_scoped_related("children", BetaCriteriaChild.name == "a").first()
            assert [child.name for child in row.children] == ["a"]
    finally:
        db.dispose()
