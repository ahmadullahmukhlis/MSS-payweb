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


def test_composite_and_attached_schema_actions():
    from pyweb.database_foreign_key_action_contract import action_inventory
    engine=create_engine("sqlite://")
    try:
        with engine.begin() as c:
            c.exec_driver_sql("ATTACH DATABASE ':memory:' AS audit")
            c.exec_driver_sql("CREATE TABLE audit.parent (a INTEGER,b INTEGER,PRIMARY KEY(a,b))")
            c.exec_driver_sql("CREATE TABLE audit.child (a INTEGER,b INTEGER,FOREIGN KEY(a,b) REFERENCES parent(a,b) ON DELETE SET NULL ON UPDATE CASCADE)")
        assert action_inventory(SimpleNamespace(engine=engine),"child",schema="audit")=={
            ("a","b"):{"ondelete":"SET NULL","onupdate":"CASCADE"}}
    finally:engine.dispose()

def test_ambiguous_foreign_key_actions_rejected():
    engine=create_engine("sqlite://")
    try:
        with engine.begin() as c:
            c.exec_driver_sql("CREATE TABLE parent (id INTEGER PRIMARY KEY)")
            c.exec_driver_sql("CREATE TABLE child (parent_id INTEGER,FOREIGN KEY(parent_id) REFERENCES parent(id),FOREIGN KEY(parent_id) REFERENCES parent(id) ON DELETE CASCADE)")
        with pytest.raises(ValueError,match="Ambiguous foreign key"):
            verify_actions(SimpleNamespace(engine=engine),"child",{})
    finally:engine.dispose()
