import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_relation_components import relation_components


class AuditRelationComponents(Model):
    __tablename__ = "test_orm_relation_components"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditRelationComponents.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 2), (2, 1), (2, 3), (4, 4)]:
            AuditRelationComponents.create(session, a=a, b=b)
        AuditRelationComponents.create(session, a=999, b=999, private=1)
        yield AuditRelationComponents.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = relation_components(scoped, "a", "b")
    assert len(result["groups"]) == 2
    assert result["membership"][1] == result["membership"][3]
    assert result["loops"] == {4}
    assert result["mutual"] == {frozenset((1, 2))}
    assert result["redundant"] == [(2, 1), (4, 4)]


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        relation_components(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        relation_components(scoped, "private", "b")
