from pyweb import database_foreign_key_schema_contract as m
from sqlalchemy import create_engine
from types import SimpleNamespace
import pytest
@pytest.fixture
def db():
    e=create_engine('sqlite://')
    with e.begin() as c:
        c.exec_driver_sql('CREATE TABLE parent(id INTEGER PRIMARY KEY)')
        c.exec_driver_sql('CREATE TABLE child(id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES parent(id))')
    yield SimpleNamespace(engine=e)
    e.dispose()

def test_foreign_key_inventory(db):
    assert m.foreign_key_inventory(db,'child')==((('parent_id',),'parent',('id',)),)

def test_foreign_key_count(db):
    assert m.foreign_key_count(db,'child')==1

def test_foreign_key_targets(db):
    assert m.foreign_key_targets(db,'child')==('parent',)

def test_foreign_key_local_columns(db):
    assert m.foreign_key_local_columns(db,'child')==('parent_id',)

def test_foreign_keys_to(db):
    assert len(m.foreign_keys_to(db,'child','parent'))==1

def test_foreign_key_report(db):
    assert m.foreign_key_report(db,'child',[(('parent_id',),'parent',('id',))])['valid']

def test_require_foreign_keys(db):
    assert len(m.require_foreign_keys(db,'child',[]))==1

def test_foreign_key_changes(db):
    assert m.foreign_key_changes([],m.foreign_key_inventory(db,'child'))['added']==m.foreign_key_inventory(db,'child')

def test_foreign_key_batch(db):
    assert m.foreign_key_batch(db,['parent'])=={'parent':()}

def test_foreign_key_reverse_inventory(db):
    assert m.foreign_key_reverse_inventory(db,['child'])=={'parent':(('child',('parent_id',),('id',)),)}
