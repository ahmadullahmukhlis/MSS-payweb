import pytest
from sqlalchemy import Integer, String, UniqueConstraint, create_engine, select
from sqlalchemy.orm import Mapped, mapped_column, Session
from pyweb.database import Model, SoftDeletes
from pyweb.orm_native_upsert import upsert_rows


class UpsertItem(Model):
    __tablename__ = "native_upsert_test_item"
    __table_args__ = (UniqueConstraint("tenant", "sku"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    tenant: Mapped[str] = mapped_column(String)
    sku: Mapped[str] = mapped_column(String)
    label: Mapped[str] = mapped_column(String)


class DeletedItem(SoftDeletes, Model):
    __tablename__ = "native_upsert_deleted_test_item"
    id: Mapped[int] = mapped_column(primary_key=True)


@pytest.fixture
def engine():
    engine = create_engine("sqlite://")
    UpsertItem.__table__.create(engine)
    yield engine
    engine.dispose()


def write(session, rows, **kwargs):
    return upsert_rows(session, UpsertItem, rows, conflict=("tenant", "sku"),
                       allowed=("tenant", "sku", "label"), **kwargs)


def test_insert_update_ignore_and_refresh(engine):
    with Session(engine) as session, session.begin():
        r = write(session, [{"tenant":"a","sku":"1","label":"first"}], update=("label",))
        assert r.submitted == r.affected == 1
        obj = session.get(UpsertItem, r.identities[0][0])
        assert obj.label == "first"
        r = write(session, [{"tenant":"a","sku":"1","label":"second"},
                            {"tenant":"b","sku":"1","label":"other"}], update=("label",))
        assert r.affected == 2
        assert obj.label == "second"
        r = write(session, [{"tenant":"a","sku":"1","label":"ignored"}])
        assert r.affected == 0
        assert obj.label == "second"


@pytest.mark.parametrize("rows,options", [
    ([{"tenant":"a","sku":"1","label":"x"}]*2, {}),
    ([{"tenant":None,"sku":"1","label":"x"}], {}),
    ([{"tenant":"a","sku":"1","label":"x","id":5}], {}),
    ([{"tenant":"a","sku":"1","label":"x"}], {"update":("tenant",)}),
    ([{"tenant":"a","sku":"1","label":"x"}], {"max_bindings":2}),
    ([{"tenant":"a","sku":"1","label":"x"}]*2, {"max_rows":1}),
])
def test_reject_before_mutation(engine, rows, options):
    with Session(engine) as session, session.begin():
        with pytest.raises(ValueError):
            write(session, rows, **options)
        assert session.scalars(select(UpsertItem)).all() == []


def test_rollback_and_empty(engine):
    with Session(engine) as session:
        session.begin()
        assert write(session, []).submitted == 0
        write(session, [{"tenant":"a","sku":"1","label":"x"}])
        session.rollback()
        assert session.scalars(select(UpsertItem)).all() == []


def test_model_and_transaction_guard(engine):
    with Session(engine) as session:
        with pytest.raises(RuntimeError):
            write(session, [])
        with session.begin():
            with pytest.raises(ValueError):
                upsert_rows(session, DeletedItem, [], conflict=("id",), allowed=("id",))
            session.add(UpsertItem(tenant="a", sku="1", label="pending"))
            with pytest.raises(RuntimeError):
                write(session, [])
