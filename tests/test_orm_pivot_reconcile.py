import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_pivot_reconcile import pivot_reconcile


class AuditPivotReconcile(Model):
    __tablename__ = "test_orm_pivot_reconcile"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditPivotReconcile.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 2), (2, 4), (3, 4), (4, 8)]:
            AuditPivotReconcile.create(session, a=a, b=b)
        AuditPivotReconcile.create(session, a=999, b=999, private=1)
        yield AuditPivotReconcile.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = pivot_reconcile(scoped, "a", "b")
    assert len(result["untouched"]) == 4
    plan = pivot_reconcile(scoped, "a", "b", desired={1: [3], 2: [4]}, max_removals=1)
    assert plan["attach"] == {(1, 3)}
    assert plan["detach"] == {(1, 2)}
    assert plan["keep"] == {(2, 4)}
    assert plan["untouched"] == {(3, 4), (4, 8)}
    with pytest.raises(ValueError, match="Removal"):
        pivot_reconcile(scoped, "a", "b", desired={1: []})


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        pivot_reconcile(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        pivot_reconcile(scoped, "private", "b")
