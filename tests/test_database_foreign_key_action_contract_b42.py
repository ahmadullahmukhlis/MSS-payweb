import pytest
from sqlalchemy import create_engine,text
from types import SimpleNamespace
from pyweb.database_foreign_key_action_contract import verify_actions
@pytest.fixture
def db():
    e=create_engine('sqlite://')
    with e.begin() as c:
        c.execute(text('CREATE TABLE parent (id INTEGER PRIMARY KEY)'))
        c.execute(text('CREATE TABLE child (parent_id INTEGER REFERENCES parent(id) ON DELETE CASCADE ON UPDATE SET NULL, other_id INTEGER REFERENCES parent(id))'))
    yield SimpleNamespace(engine=e)
    e.dispose()
def run(db,actions,cols=('parent_id',)): return verify_actions(db,'child',{cols:actions})

def test_delete_cascade(db):
    assert run(db,{'ondelete':'CASCADE'})[('parent_id',)]['ondelete']=='CASCADE'

def test_update_set_null(db):
    assert run(db,{'onupdate':'SET NULL'})

def test_case_insensitive(db):
    assert run(db,{'ondelete':'cascade'})

def test_default_action(db):
    assert run(db,{'ondelete':'NO ACTION'},('other_id',))

def test_mismatch(db):
    with pytest.raises(ValueError): run(db,{'ondelete':'RESTRICT'})

def test_unknown_column(db):
    with pytest.raises(ValueError): run(db,{'ondelete':'CASCADE'},('missing',))

def test_unknown_action(db):
    with pytest.raises(ValueError): run(db,{'ondelete':'DROP'})

def test_unknown_option(db):
    with pytest.raises(ValueError): run(db,{'other':'CASCADE'})

def test_empty_actions(db):
    with pytest.raises(ValueError): run(db,{})

def test_duplicate_columns(db):
    with pytest.raises(ValueError): run(db,{'ondelete':'CASCADE'},('parent_id','parent_id'))
