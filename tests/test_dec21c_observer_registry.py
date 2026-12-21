import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.observer_registry import ObserverRegistry

class Item(Model):
    __tablename__='dec21c_observer_items'
    id:Mapped[int]=mapped_column(primary_key=True)

class Observer:
    def __init__(self): self.calls=[]
    def after_insert(self,item,connection): self.calls.append(item.id)

@pytest.fixture
def registry():
    r=ObserverRegistry()
    yield r
    r.clear()

def test_register(registry):
    o=Observer()
    registry.register('item',Item,o)
    db=Database('sqlite://')
    Item.__table__.create(db.engine)
    with db.transaction() as s: s.add(Item(id=7))
    assert o.calls==[7]
    db.engine.dispose()
def test_register_if_missing(registry):
    assert registry.register_if_missing('item',Item,Observer())
    assert not registry.register_if_missing('item',Item,Observer())
def test_has(registry): assert registry.register('item',Item,Observer()).has('item')
def test_names(registry): assert registry.register('item',Item,Observer()).names()==('item',)
def test_names_for(registry): assert registry.register('item',Item,Observer()).names_for(Item)==('item',)
def test_count(registry): assert registry.register('item',Item,Observer()).count()==1
def test_remove(registry):
    registry.register('item',Item,Observer())
    assert registry.remove('item') and not registry.has('item')
def test_clear(registry):
    registry.register('item',Item,Observer())
    assert registry.clear()==1
def test_catalog(registry):
    assert registry.register('item',Item,Observer()).catalog()=={'item':{'model':'Item','callbacks':('after_insert',)}}
def test_using(registry):
    with registry.using('item',Item,Observer()): assert registry.has('item')
    assert not registry.has('item')
