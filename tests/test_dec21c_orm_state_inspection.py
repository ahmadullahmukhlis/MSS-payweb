from pyweb.model_lifecycle import identity, is_persistent, is_pending, is_transient, is_detached, is_deleted, changed_fields, field_history, loaded_fields, unloaded_fields
import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column
from pyweb.database import Database,Model
class LifecycleItem(Model):
    __tablename__='dec21c_lifecycle_items'
    id:Mapped[int]=mapped_column(primary_key=True)
    name:Mapped[str]

def test_identity():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert identity(item)==(1,)

def test_is_persistent():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert is_persistent(item)

def test_is_pending():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert not is_pending(item)

def test_is_transient():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert is_transient(LifecycleItem(name='new'))

def test_is_detached():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert not is_detached(item)

def test_is_deleted():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert not is_deleted(item)

def test_changed_fields():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert changed_fields(item)==('name',)

def test_field_history():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert field_history(item,'name')=={'added':('changed',),'deleted':('initial',),'unchanged':()}

def test_loaded_fields():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert loaded_fields(item)==('id','name')

def test_unloaded_fields():
    db=Database('sqlite://')
    LifecycleItem.__table__.create(db.engine)
    with db.transaction() as session:
        item=LifecycleItem(id=1,name='initial')
        session.add(item)
        session.flush()
        item.name='changed'
        assert unloaded_fields(item)==()
