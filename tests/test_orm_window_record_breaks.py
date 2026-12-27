import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_window_record_breaks as filters


class FilterWindowRecordBreaks(Model):
    __tablename__ = "test_orm_window_record_breaks"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterWindowRecordBreaks.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, 2), (1, 4), (1, 4), (1, 1), (2, 5), (2, 1)]:
                FilterWindowRecordBreaks.create(session, a=a, b=b, tenant=tenant)
        yield FilterWindowRecordBreaks.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_new_high(scoped):
    filtered = filters.new_high(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [2]
    assert len(scoped.get()) == 6


def test_new_low(scoped):
    filtered = filters.new_low(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [4, 6]
    assert len(scoped.get()) == 6


def test_retest_high(scoped):
    filtered = filters.retest_high(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [3]
    assert len(scoped.get()) == 6


def test_large_step(scoped):
    filtered = filters.large_step(scoped, "a", "b", "id", 3)
    assert [row.position for row in scoped.session.execute(filtered)] == [4, 6]
    assert len(scoped.get()) == 6


def test_last_maximum(scoped):
    filtered = filters.last_maximum(scoped, "a", "b", "id")
    assert [row.position for row in scoped.session.execute(filtered)] == [3, 5]
    assert len(scoped.get()) == 6


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.new_high(scoped, "a", "b", "a")
