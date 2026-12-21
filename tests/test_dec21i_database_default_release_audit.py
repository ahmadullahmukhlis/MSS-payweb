from sqlalchemy import create_engine,text
from types import SimpleNamespace
def make_db():
    engine=create_engine('sqlite://')
    with engine.begin() as c: c.execute(text("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT DEFAULT 'new')"))
    return SimpleNamespace(engine=engine)
from pyweb.database_column_default_contract import default_inventory, default_columns, defaultless_columns, default_changes, default_report, default_batch_audit, require_default_batch, default_required_columns, default_forbidden_columns, default_release_gate

def test_default_inventory():
    db=make_db()
    assert default_inventory(db,'items')['name']=="'new'"


def test_default_columns():
    db=make_db()
    assert default_columns({'a':None,'b':'1'})==('b',)


def test_defaultless_columns():
    db=make_db()
    assert defaultless_columns({'a':None})==('a',)


def test_default_changes():
    db=make_db()
    assert default_changes({}, {'a':None})['a']['added']


def test_default_report():
    db=make_db()
    assert default_report(db,'items',{'name':"'new'"})['ready']


def test_default_batch_audit():
    db=make_db()
    assert default_batch_audit(db,{'items':{'name':"'new'"}})['items']['ready']


def test_require_default_batch():
    db=make_db()
    assert require_default_batch(db,{'items':{'name':"'new'"}})['items']['ready']


def test_default_required_columns():
    db=make_db()
    assert default_required_columns(db,'items',['name'])=={'name':"'new'"}


def test_default_forbidden_columns():
    db=make_db()
    assert default_forbidden_columns(db,'items',['id'])


def test_default_release_gate():
    db=make_db()
    assert default_release_gate(db,{'items':{'name':"'new'"}})()
