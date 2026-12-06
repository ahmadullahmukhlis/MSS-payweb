from decimal import Decimal
import pytest
from sqlalchemy import Numeric
from sqlalchemy.orm import Mapped, mapped_column
from pyweb import Database, Model, SoftDeletes
from pyweb.model_tools import fill, boolean, decimal, observe


class LifecycleProduct(SoftDeletes, Model):
    __tablename__ = 'test_lifecycle_products'
    __fillable__ = ('name', 'active', 'price')
    __casts__ = {'active': boolean, 'price': decimal}
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    active: Mapped[bool]
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    internal: Mapped[str] = mapped_column(default='private')


def test_fill_rejects_unlisted_and_casts_before_assignment():
    item = LifecycleProduct(name='old', active=True, price=Decimal('1'))
    with pytest.raises(ValueError):
        fill(item, {'name': 'new', 'internal': 'public'})
    with pytest.raises(ValueError):
        fill(item, {'name': 'new', 'active': 'invalid'})
    assert item.name == 'old'
    assert fill(item, {'name': 'new', 'active': 'false', 'price': '12.50'}) is item
    assert item.active is False and item.price == Decimal('12.50')


@pytest.mark.parametrize('value', [True, 1.1, 'NaN', 'Infinity', 'invalid'])
def test_decimal_rejects_ambiguous_or_nonfinite(value):
    with pytest.raises(ValueError):
        decimal(value)


def test_lifecycle_and_unregister(tmp_path):
    db = Database(f'sqlite:///{tmp_path / "lifecycle.sqlite"}')
    LifecycleProduct.__table__.create(db.engine)
    seen = []
    class Observer:
        def before_insert(self, target, connection): seen.append('creating')
        def after_insert(self, target, connection): seen.append('created')
        def before_update(self, target, connection): seen.append('updating')
        def after_update(self, target, connection): seen.append('updated')
        def after_delete(self, target, connection): seen.append('deleted')
    remove = observe(LifecycleProduct, Observer())
    try:
        with db.transaction() as s:
            item = fill(LifecycleProduct(), {'name': 'item', 'active': 'true', 'price': '5.50'})
            item.save(s)
            item.name = 'item'
            s.flush()
            item.name = 'changed'
            item.save(s)
            item.delete(s)
            item.restore(s)
            item.delete(s, force=True)
        assert seen == ['creating', 'created', 'updating', 'updated', 'updating', 'updated', 'updating', 'updated', 'deleted']
    finally:
        remove()
        remove()
    with db.transaction() as s:
        fill(LifecycleProduct(), {'name': 'other', 'active': True, 'price': 2}).save(s)
    assert seen[-1] == 'deleted' and seen.count('created') == 1


def test_observer_failure_rolls_back(tmp_path):
    db = Database(f'sqlite:///{tmp_path / "rollback.sqlite"}')
    LifecycleProduct.__table__.create(db.engine)
    class Observer:
        def after_insert(self, target, connection): raise RuntimeError('stop')
    remove = observe(LifecycleProduct, Observer())
    try:
        with pytest.raises(RuntimeError), db.transaction() as s:
            fill(LifecycleProduct(), {'name': 'item', 'active': True, 'price': 3}).save(s)
    finally:
        remove()
    with db.transaction() as s:
        assert LifecycleProduct.query(s).count() == 0
