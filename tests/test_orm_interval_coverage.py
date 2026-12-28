import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_interval_coverage import interval_coverage


class AuditIntervalCoverage(Model):
    __tablename__ = "test_orm_interval_coverage"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditIntervalCoverage.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 4), (2, 5), (5, 6), (7, 8)]:
            AuditIntervalCoverage.create(session, a=a, b=b)
        AuditIntervalCoverage.create(session, a=999, b=999, private=1)
        yield AuditIntervalCoverage.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = interval_coverage(scoped, "a", "b")
    assert result["merged"] == [(1, 6), (7, 8)]
    assert result["gaps"] == [(6, 7)]
    assert result["overlaps"] == [(2, 4, 2)]
    assert result["covered"] == 6
    assert result["peaks"] == [(2, 4)]
    with pytest.raises(ValueError):
        interval_coverage(scoped, "b", "a")


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        interval_coverage(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        interval_coverage(scoped, "private", "b")
