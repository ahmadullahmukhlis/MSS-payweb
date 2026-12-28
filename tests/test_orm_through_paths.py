import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_through_paths import through_paths


class AuditThroughPaths(Model):
    __tablename__ = "test_orm_through_paths"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditThroughPaths.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 2), (1, 3), (2, 4), (3, 4), (2, 1)]:
            AuditThroughPaths.create(session, a=a, b=b)
        AuditThroughPaths.create(session, a=999, b=999, private=1)
        yield AuditThroughPaths.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = through_paths(scoped, "a", "b")
    assert result["via"][1, 4] == {2, 3}
    assert result["targets"][1] == {4}
    assert (1, 2) in result["returns"]
    assert 3 in result["unresolved"]
    assert 1 in through_paths(scoped, "a", "b", include_self=True)["targets"][1]
    with pytest.raises(ValueError, match="Expansion"):
        through_paths(scoped, "a", "b", max_paths=1)


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        through_paths(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        through_paths(scoped, "private", "b")
