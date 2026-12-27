import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb.orm_cohort_retention import cohort_retention


class AuditCohortRetention(Model):
    __tablename__ = "test_orm_cohort_retention"
    __hidden__ = ("private",)
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int]
    b: Mapped[int]
    private: Mapped[int] = mapped_column(default=0)


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    AuditCohortRetention.__table__.create(db.engine)
    with db.transaction() as session:
        for a, b in [(1, 2), (1, 2), (2, 2), (3, 3), (1, 4)]:
            AuditCohortRetention.create(session, a=a, b=b)
        AuditCohortRetention.create(session, a=999, b=999, private=1)
        yield AuditCohortRetention.query(session).where("private", 0).order_by("id")
    db.engine.dispose()


def test_results(scoped):
    result = cohort_retention(scoped, "a", "b")
    assert result["cohorts"] == {1: 2, 2: 2, 3: 3}
    assert result["active"][2, 0] == 2
    assert result["retention"][2, 2] == 0.5
    assert result["revived"] == [(1, 4)]
    assert result["last_observed_age"][3] == 1
    assert cohort_retention(scoped, "a", "b", through=2)["cohorts"] == {1: 2, 2: 2}


def test_projection_limits(scoped):
    with pytest.raises(ValueError, match="Projection exceeds"):
        cohort_retention(scoped, "a", "b", max_rows=1)
    with pytest.raises(ValueError, match="Invalid projection"):
        cohort_retention(scoped, "private", "b")
