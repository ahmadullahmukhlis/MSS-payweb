import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_event_sessions import event_sessions


class AuditEventSessions(Model):
    __tablename__ = "test_orm_event_sessions"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditEventSessions.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 1), (2, 2), (1, 3), (1, 6)]:
            AuditEventSessions.create(session, a=a, b=b)
        AuditEventSessions.create(session, a=999, b=999, private=1)
        yield AuditEventSessions.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = event_sessions(scoped, "a", "b")
    assert result["sessions"][1] == [[1, 3], [6]]
    assert result["membership"][3] == (1, 1)
    assert result["idle"] == [(1, 3, 6)]
    assert result["repeat"] == {1}
    assert result["singletons"] == [(1, 1), (2, 0)]


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        event_sessions(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        event_sessions(scoped, "private", "b")
