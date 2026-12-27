import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_notification_receipts as filters


class FilterNotificationReceipts(Model):
    __tablename__ = "test_orm_notification_receipts"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterNotificationReceipts.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(1, None), (1, 3), (2, 9), (9, 8), (11, None)]:
                FilterNotificationReceipts.create(session, a=a, b=b, tenant=tenant)
        yield FilterNotificationReceipts.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_pending(scoped):
    filtered = filters.pending(scoped, "a", "b", 10, 3)
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 5


def test_late(scoped):
    filtered = filters.late(scoped, "a", "b", 10, 3)
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_timely(scoped):
    filtered = filters.timely(scoped, "a", "b", 10, 3)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_bad_receipt(scoped):
    filtered = filters.bad_receipt(scoped, "a", "b", 10)
    assert [row.id for row in filtered.get()] == [4]
    assert len(scoped.get()) == 5


def test_prunable(scoped):
    filtered = filters.prunable(scoped, "a", "b", 10, 5, 3)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_invalid_input(scoped):
    with pytest.raises(ValueError):
        filters.pending(scoped, "unknown", "b", 10, 3)
