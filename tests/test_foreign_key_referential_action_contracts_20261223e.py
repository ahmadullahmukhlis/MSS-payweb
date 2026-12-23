import pytest
from types import SimpleNamespace
from sqlalchemy import create_engine,text
from pyweb import database_foreign_key_schema_contract as m
@pytest.fixture
def db():
    engine=create_engine('sqlite://')
    with engine.begin() as c:
        c.execute(text('CREATE TABLE parents (id INTEGER PRIMARY KEY)'))
        c.execute(text('CREATE TABLE children (id INTEGER PRIMARY KEY, parent_id INTEGER REFERENCES parents(id) ON DELETE CASCADE)'))
    yield SimpleNamespace(engine=engine)
    engine.dispose()

def test_foreign_key_action(db):
    assert m.foreign_key_action('cascade')=='CASCADE'

def test_foreign_key_action_inventory(db):
    assert m.foreign_key_action_inventory(db,'children')[0]['ondelete']=='CASCADE'

def test_foreign_key_action_contract(db):
    assert len(m.foreign_key_action_contract(m.foreign_key_action_inventory(db,'children')))==1

def test_foreign_key_action_diff(db):
    rows=m.foreign_key_action_inventory(db,'children');assert not any(m.foreign_key_action_diff(rows,rows).values())

def test_foreign_key_require_actions(db):
    with pytest.raises(ValueError):m.foreign_key_require_actions(db,'children',[])

def test_foreign_key_cascade_targets(db):
    assert m.foreign_key_cascade_targets(m.foreign_key_action_inventory(db,'children'))==('parents',)

def test_foreign_key_require_no_cascade(db):
    with pytest.raises(ValueError):m.foreign_key_require_no_cascade(m.foreign_key_action_inventory(db,'children'))

def test_foreign_key_action_batch(db):
    assert m.foreign_key_action_batch(db,['parents'])=={'parents':()}

def test_foreign_key_action_batch_diff(db):
    assert m.foreign_key_action_batch_diff({'t':[]},{'t':[]})['t']['changed']=={}

def test_foreign_key_action_release_gate(db):
    expected=m.foreign_key_action_batch(db,['children']);assert m.foreign_key_action_release_gate(db,expected)==expected
