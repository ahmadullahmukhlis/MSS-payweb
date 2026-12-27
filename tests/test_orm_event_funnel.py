import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_event_funnel import event_funnel


class AuditEventFunnel(Model):
    __tablename__ = "test_orm_event_funnel"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditEventFunnel.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 1), (2, 1), (2, 3), (1, 2), (1, 3)]:
            AuditEventFunnel.create(session, a=a, b=b)
        AuditEventFunnel.create(session, a=999, b=999, private=1)
        yield AuditEventFunnel.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = event_funnel(scoped, "a", "b")
    assert result["paths"][1] == [0, 3, 4]
    assert result["skipped"] == [2]
    assert result["dropoffs"] == {2: 2}
    assert result["reached"] == [2, 1, 1]
    assert result["conversion"] == [1, 0.5, 1]


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        event_funnel(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        event_funnel(scoped, "private", "b")
