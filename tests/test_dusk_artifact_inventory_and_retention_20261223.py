import json
import pytest
from pyweb.dusk_artifacts import *
@pytest.fixture
def root(tmp_path):
    (tmp_path/'browser-0123456789abcdef.json').write_text(json.dumps({'console_types':['error','log']}))
    return tmp_path

def test_artifact_root(root):
    assert artifact_root(root)==root

def test_artifact_name(root):
    assert artifact_name('browser-0123456789abcdef.json').endswith('.json')

def test_artifact_path(root):
    with pytest.raises(ValueError):artifact_path(root,'../x.json')

def test_artifact_inventory(root):
    assert artifact_inventory(root)==('browser-0123456789abcdef.json',)

def test_read_console_types(root):
    assert read_console_types(root,'browser-0123456789abcdef.json')==('error','log')

def test_console_summary(root):
    assert console_summary(root,'browser-0123456789abcdef.json')=={'error':1,'log':1}

def test_artifact_size(root):
    assert artifact_size(root,'browser-0123456789abcdef.json')>0

def test_artifact_report(root):
    assert artifact_report(root)[0]['bytes']>0

def test_retention_candidates(root):
    import time
    assert retention_candidates(root,before=time.time()+100)==artifact_inventory(root)

def test_remove_artifacts(root):
    with pytest.raises(ValueError):remove_artifacts(root,list(artifact_inventory(root)))
    assert remove_artifacts(root,list(artifact_inventory(root)),confirm=True)==1
