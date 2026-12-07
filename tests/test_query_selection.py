from datetime import date, datetime
import pytest
from sqlalchemy.orm import Mapped, mapped_column
from pyweb import Database, Model, SoftDeletes


class Entry(SoftDeletes, Model):
    __tablename__ = "query_selection_entries"
    id: Mapped[int] = mapped_column(primary_key=True)
    tenant: Mapped[int]
    amount: Mapped[int]
    minimum: Mapped[int]
    created_at: Mapped[datetime]
    __query_scopes__ = (lambda model, session: model.tenant == session.info["tenant"],)


@pytest.fixture
def q():
    db = Database("sqlite://")
    Entry.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.info["tenant"] = 1
            for i, tenant, amount, year in [(1,1,10,2024),(2,1,20,2025),(3,1,30,2025),(4,2,40,2025),(5,1,50,2025)]:
                row = Entry.create(s,id=i,tenant=tenant,amount=amount,minimum=20,created_at=datetime(year,1,1,12,i))
                if i == 5:
                    row.delete(s)
            yield Entry.query(s)
    finally:
        db.engine.dispose()


def test_conditional(q):
    callback = lambda query: query.where("id", 2)
    assert q.when(True, callback).sole().id == 2
    assert q.when(False, callback) is q
    assert q.when(False, callback, lambda query: query.where("id", 1)).sole().id == 1
    assert q.unless(False, callback).sole().id == 2
    assert q.unless(True, callback) is q
    with pytest.raises(TypeError):
        q.when(True, lambda query: 1)


def test_predicates(q):
    assert q.where_all(Entry.amount >= 20, Entry.amount <= 20).sole().id == 2
    assert q.where_none(Entry.id == 1, Entry.id == 3).sole().id == 2
    assert q.where_column("amount", "=", "minimum").sole().id == 2
    with pytest.raises(ValueError):
        q.where_none()
    with pytest.raises(ValueError):
        q.where_column("amount", "invalid", "minimum")


def test_calendar_and_order(q):
    assert q.where_date("created_at", date(2024,1,1)).sole().id == 1
    assert q.where_year("created_at", 2025).count() == 2
    assert q.latest().first().id == 3
    assert q.oldest().first().id == 1
    with pytest.raises(ValueError):
        q.where_year("created_at", 0)
    with pytest.raises(TypeError):
        q.where_date("amount", date(2025,1,1))


def test_selection_and_pagination(q):
    assert q.where("id", 4).doesnt_exist()
    assert not q.doesnt_exist()
    assert [r.id for r in q.order_by("id").find_many([1,4,5])] == [1]
    first = q.order_by("id").simple_page(1,2)
    assert [r.id for r in first["data"]] == [1,2]
    assert first["has_more"]
    second = q.order_by("id").simple_page(2,2)
    assert [r.id for r in second["data"]] == [3]
    assert not second["has_more"]
    with pytest.raises(ValueError):
        q.simple_page()
    with pytest.raises(ValueError):
        q.order_by("id").limit(1).simple_page()
