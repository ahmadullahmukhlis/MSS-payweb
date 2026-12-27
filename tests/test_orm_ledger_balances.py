import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_ledger_balances as filters


class FilterLedgerBalances(Model):
    __tablename__ = "test_orm_ledger_balances"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterLedgerBalances.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(10, 0), (0, 5), (2, 3), (0, 0), (-1, 0), (None, 5)]:
                FilterLedgerBalances.create(session, a=a, b=b, tenant=tenant)
        yield FilterLedgerBalances.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_valid_posting(scoped):
    filtered = filters.valid_posting(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 6


def test_malformed(scoped):
    filtered = filters.malformed(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [3, 4, 5, 6]
    assert len(scoped.get()) == 6


def test_net_band(scoped):
    filtered = filters.net_band(scoped, "a", "b", -5, -2)
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 6


def test_gross_over(scoped):
    filtered = filters.gross_over(scoped, "a", "b", 7)
    assert [row.id for row in filtered.get()] == [1]
    assert len(scoped.get()) == 6


def test_unbalanced(scoped):
    filtered = filters.unbalanced(scoped, "a", "b", 3)
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 6


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.valid_posting(scoped, "unknown", "b")
