import pytest
from pyweb import Database, Model, SoftDeletes
from sqlalchemy.orm import Mapped, mapped_column


class Product(SoftDeletes, Model):
    __tablename__ = "query_extension_products"
    id: Mapped[int] = mapped_column(primary_key=True)
    tenant: Mapped[int]
    name: Mapped[str]
    price: Mapped[int]
    __query_scopes__ = (lambda model, session: model.tenant == session.info["tenant"],)


@pytest.fixture
def session():
    db = Database("sqlite://")
    Product.__table__.create(db.engine)
    try:
        with db.transaction() as s:
            s.info["tenant"] = 1
            for i, tenant, name, price in [(1,1,"Apple",10),(2,1,"Berry",20),(3,1,"Apple",30),(4,2,"Hidden",40)]:
                Product.create(s,id=i,tenant=tenant,name=name,price=price)
            yield s
    finally:
        db.engine.dispose()


def test_filters(session):
    q = Product.query(session)
    assert q.where_not_in("id",[1,3]).sole().id == 2
    assert q.where_not_between("price",10,20).sole().id == 3
    assert q.where_like("name","apple",insensitive=True).count() == 2


def test_order_and_selection(session):
    q = Product.query(session).order_by("id")
    assert q.offset(1).first_or_fail().id == 2
    assert q.reorder("id",descending=True).first_or_fail().id == 3
    assert q.value("price") == 10
    assert set(q.distinct_values("name")) == {"Apple","Berry"}
    assert q.aggregate("price","sum") == 60
    assert q.aggregate("price","avg") == 20
    with pytest.raises(LookupError):
        q.sole()
    with pytest.raises(LookupError):
        q.where("id",999).first_or_fail()
    with pytest.raises(ValueError):
        q.offset(-1)


def test_bulk_update(session):
    q = Product.query(session)
    assert q.where("name","Apple").bulk_update({"price":99},allowed=("price",)) == 2
    assert q.where("price",99).count() == 2
    with pytest.raises(ValueError):
        q.bulk_update({"id":8},allowed=("id",))
    with pytest.raises(ValueError):
        q.limit(1).bulk_update({"price":0},allowed=("price",))
    session.info["tenant"] = 2
    assert q.sole().price == 40


def test_bulk_delete(session):
    q = Product.query(session)
    assert q.where("id",1).bulk_delete() == 1
    assert q.count() == 2
    assert q.only_trashed().sole().id == 1
    assert q.only_trashed().bulk_delete(force=True) == 1
    assert q.with_trashed().count() == 2
    session.info["tenant"] = 2
    assert q.count() == 1
