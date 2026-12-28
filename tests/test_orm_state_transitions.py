import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_state_transitions import state_transitions


class AuditStateTransitions(Model):
    __tablename__ = "test_orm_state_transitions"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditStateTransitions.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 2), (2, 2), (1, 2), (2, 3)]:
            AuditStateTransitions.create(session, a=a, b=b)
        AuditStateTransitions.create(session, a=999, b=999, private=1)
        yield AuditStateTransitions.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = state_transitions(scoped, "a", "b")
    assert result["counts"] == {(2, 2): 1, (2, 3): 1}
    assert result["probabilities"][2, 3] == 0.5
    assert result["final"] == {1: 2, 2: 3}
    assert result["repeated"] == [2]
    assert state_transitions(scoped, "a", "b", allowed={(2, 3)})["violations"] == [(2, (2, 2))]


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        state_transitions(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        state_transitions(scoped, "private", "b")
