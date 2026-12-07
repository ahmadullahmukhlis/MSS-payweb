import pytest
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy import inspect
from pyweb import Database, Model, SoftDeletes


class Record(SoftDeletes, Model):
    __tablename__ = "lifecycle_records"
    id: Mapped[int] = mapped_column(primary_key=True)
    tenant: Mapped[int]
    name: Mapped[str]
    amount: Mapped[int]
    __query_scopes__ = (lambda model, session: model.tenant == session.info["tenant"],)


@pytest.fixture
def session():
    db = Database("sqlite://")
    Record.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.info["tenant"] = 1
            Record.create(s,id=1,tenant=1,name="one",amount=10)
            Record.create(s,id=2,tenant=2,name="two",amount=20)
            yield s
    finally:
        db.engine.dispose()


def test_dirty_and_reload(session):
    row = Record.find(session,1)
    assert row.is_clean()
    assert row.fill({"amount":15},allowed=("amount",)) is row
    assert row.is_dirty("amount") and not row.is_dirty("name")
    assert row.dirty_values() == {"amount":15}
    assert row.original_values()["amount"] == 10
    with pytest.raises(ValueError):
        row.fill({"id":9},allowed=("id",))
    assert row.refresh(session).amount == 10
    row.amount = 17
    assert row.fresh(session) is row and row.amount == 10
    session.info["tenant"] = 2
    assert row.fresh(session) is None


def test_replication_and_trash(session):
    row = Record.find(session,1)
    clone = row.replicate(allowed=("tenant","name","amount"),overrides={"name":"copy"})
    assert inspect(clone).transient and clone.id is None and clone.name == "copy"
    assert not row.trashed()
    row.delete(session)
    assert row.trashed()
    with pytest.raises(ValueError):
        row.replicate(allowed=("id",))


def test_lookup_creation(session):
    allowed = ("tenant","name","amount")
    match = {"tenant":1,"name":"new"}
    candidate = Record.first_or_new(session,match,{"amount":12},allowed=allowed)
    assert inspect(candidate).transient
    row = Record.first_or_create(session,match,{"amount":12},allowed=allowed)
    assert inspect(row).persistent
    assert Record.first_or_create(session,match,{"amount":99},allowed=allowed) is row
    assert row.amount == 12
    assert Record.update_or_create(session,match,{"amount":18},allowed=allowed) is row
    assert row.amount == 18
    new = Record.update_or_create(session,{"tenant":1,"name":"other"},{"amount":25},allowed=allowed)
    assert new.amount == 25 and inspect(new).persistent
    with pytest.raises(ValueError):
        Record.first_or_new(session,{},allowed=allowed)
    with pytest.raises(ValueError):
        Record.first_or_new(session,match,{"name":"override"},allowed=allowed)
