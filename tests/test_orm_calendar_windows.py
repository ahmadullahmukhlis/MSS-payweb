from datetime import date
import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_calendar_windows as filters


class FilterCalendarWindows(Model):
    __tablename__ = "test_orm_calendar_windows"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[date | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterCalendarWindows.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(date(2023, 12, 31), 1), (date(2024, 1, 1), 2), (date(2024, 2, 29), 3), (date(2024, 4, 1), 4)]:
                FilterCalendarWindows.create(session, a=a, b=b, tenant=tenant)
        yield FilterCalendarWindows.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_iso_week(scoped):
    filtered = filters.iso_week(scoped, "a", 2024, 1)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 4


def test_fiscal_year(scoped):
    filtered = filters.fiscal_year(scoped, "a", 2023, 4)
    assert [row.id for row in filtered.get()] == [1, 2, 3]
    assert len(scoped.get()) == 4


def test_quarter(scoped):
    filtered = filters.quarter(scoped, "a", date(2024, 2, 1))
    assert [row.id for row in filtered.get()] == [2, 3]
    assert len(scoped.get()) == 4


def test_last_full_months(scoped):
    filtered = filters.last_full_months(scoped, "a", date(2024, 3, 20), 2)
    assert [row.id for row in filtered.get()] == [2, 3]
    assert len(scoped.get()) == 4


def test_anniversary(scoped):
    filtered = filters.anniversary(scoped, "a", date(2020, 2, 29))
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 4


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.iso_week(scoped, "a", 2024, 54)
