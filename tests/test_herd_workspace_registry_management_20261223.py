import pytest
from pyweb.herd import Project,Workspaces
@pytest.fixture
def w(tmp_path):
    (tmp_path/'main.py').write_text('app = None')
    return Workspaces([Project('demo',tmp_path,8001)])

def test_names(w):
    assert w.names()==('demo',)

def test_get(w):
    assert w.get('demo').port==8001

def test_by_port(w):
    assert w.by_port(8001).name=='demo'

def test_with_project(w):
    with pytest.raises(ValueError):w.with_project(w.get('demo'))

def test_without_project(w):
    assert w.without_project('demo').names()==()

def test_with_port(w):
    assert w.with_port('demo',8002).get('demo').port==8002

def test_available_port(w):
    assert w.available_port(8001,end=8002)==8002

def test_inventory(w):
    assert w.inventory()[0]['port']==8001

def test_commands(w):
    assert '--reload' in w.commands(['demo'])['demo']

def test_with_name(w):
    assert w.with_name('demo','other').names()==('other',)
