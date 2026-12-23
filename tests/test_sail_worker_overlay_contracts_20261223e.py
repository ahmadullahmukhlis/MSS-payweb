import json
import pytest
from pyweb import sail_workers as m
@pytest.fixture
def root(tmp_path):
    (tmp_path/m.COMPOSE).write_text(json.dumps({'services':{'app':{'build':{'context':'./pyweb-docker'},'environment':{'APP_ENV':'local'}}}}))
    return tmp_path

def test_worker_overlay_policy(root):
    assert m.worker_overlay_policy(workers=2)=={'workers':2,'scheduler':False}

def test_validate_worker_overlay(root):
    assert len(m.validate_worker_overlay(m.overlay(root,workers=2))['services'])==2

def test_worker_overlay_names(root):
    assert m.worker_overlay_names(root,scheduler=True)==('worker-1','scheduler')

def test_worker_overlay_bytes(root):
    assert b'queue:work' in m.worker_overlay_bytes(root)

def test_worker_overlay_digest(root):
    assert len(m.worker_overlay_digest(root))==64

def test_worker_overlay_changes(root):
    assert m.worker_overlay_changes(root,{'workers':1},{'workers':2})['added']==('worker-2',)

def test_worker_overlay_preflight(root):
    assert m.worker_overlay_preflight(root)['services']==('worker-1',)

def test_worker_overlay_verify(root):
    with pytest.raises(ValueError):m.worker_overlay_verify(root,'bad')

def test_worker_overlay_read(root):
    m.write(root);assert m.worker_overlay_read(root)==m.overlay(root)

def test_worker_overlay_status(root):
    assert m.worker_overlay_status(root)['status']=='missing'
    m.write(root);assert m.worker_overlay_status(root)['status']=='matching'
