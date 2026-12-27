import pytest
from sqlalchemy.orm import Mapped, mapped_column

from pyweb.database import Database, Model
from pyweb import orm_invoice_settlement as filters


class FilterInvoiceSettlement(Model):
    __tablename__ = "test_orm_invoice_settlement"
    id: Mapped[int] = mapped_column(primary_key=True)
    a: Mapped[int | None]
    b: Mapped[int | None]
    tenant: Mapped[int]


@pytest.fixture
def scoped():
    db = Database("sqlite://")
    FilterInvoiceSettlement.__table__.create(db.engine)
    with db.transaction() as session:
        for tenant in (1, 2):
            for a, b in [(100, 0), (100, 50), (100, 150), (0, 20), (100, -1)]:
                FilterInvoiceSettlement.create(session, a=a, b=b, tenant=tenant)
        yield FilterInvoiceSettlement.query(session).where("tenant", 1).order_by("id")
    db.engine.dispose()


def test_outstanding(scoped):
    filtered = filters.outstanding(scoped, "a", "b", 50)
    assert [row.id for row in filtered.get()] == [1, 2]
    assert len(scoped.get()) == 5


def test_excess_credit(scoped):
    filtered = filters.excess_credit(scoped, "a", "b", 25)
    assert [row.id for row in filtered.get()] == [3]
    assert len(scoped.get()) == 5


def test_recovered(scoped):
    filtered = filters.recovered(scoped, "a", "b", 0.5)
    assert [row.id for row in filtered.get()] == [2, 3]
    assert len(scoped.get()) == 5


def test_partial(scoped):
    filtered = filters.partial(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [2]
    assert len(scoped.get()) == 5


def test_net_reversal(scoped):
    filtered = filters.net_reversal(scoped, "a", "b")
    assert [row.id for row in filtered.get()] == [5]
    assert len(scoped.get()) == 5


def test_invalid(scoped):
    with pytest.raises(ValueError):
        filters.outstanding(scoped, "unknown", "b", 50)
