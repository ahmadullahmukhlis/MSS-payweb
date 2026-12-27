import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_pivot_cardinality import pivot_cardinality


class AuditPivotCardinality(Model):
    __tablename__ = "test_orm_pivot_cardinality"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditPivotCardinality.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 2), (1, 2), (1, 3), (2, 3), (4, 5)]:
            AuditPivotCardinality.create(session, a=a, b=b)
        AuditPivotCardinality.create(session, a=999, b=999, private=1)
        yield AuditPivotCardinality.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = pivot_cardinality(scoped, "a", "b")
    assert result["duplicates"] == {(1, 2): 2}
    assert result["fanout"] == {1: {2, 3}}
    assert result["shared"] == {3: {1, 2}}
    assert result["unique"] == {4: 5}
    assert result["missing"] == []


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        pivot_cardinality(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        pivot_cardinality(scoped, "private", "b")
