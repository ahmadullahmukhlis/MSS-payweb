import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_dependency_layers import dependency_layers


class AuditDependencyLayers(Model):
    __tablename__ = "test_orm_dependency_layers"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditDependencyLayers.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 2), (1, 3), (2, 4), (5, 6), (6, 5), (6, 7)]:
            AuditDependencyLayers.create(session, a=a, b=b)
        AuditDependencyLayers.create(session, a=999, b=999, private=1)
        yield AuditDependencyLayers.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = dependency_layers(scoped, "a", "b")
    assert list(map(set, result["layers"])) == [{1}, {2, 3}, {4}]
    assert set(result["cycle"]) == {5, 6}
    assert result["blocked"] == {5, 6, 7}
    assert result["sources"] == [1]
    assert result["critical"] == [1, 2, 4]


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        dependency_layers(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        dependency_layers(scoped, "private", "b")
