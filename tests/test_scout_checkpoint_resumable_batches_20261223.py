import pytest
from pyweb.scout_import_checkpoint import *
@pytest.fixture
def cp():return {'indexed':3,'next_after':9,'finished':False,'task':4}

def test_validate_checkpoint(cp):
    assert validate_checkpoint(cp)==cp

def test_checkpoint_cursor(cp):
    assert checkpoint_cursor(cp)==9

def test_checkpoint_finished(cp):
    assert not checkpoint_finished(cp)

def test_checkpoint_digest(cp):
    assert len(checkpoint_digest(cp))==64

def test_checkpoint_verify(cp):
    assert checkpoint_verify(cp,checkpoint_digest(cp))

def test_checkpoint_progress(cp):
    assert checkpoint_progress([cp])['indexed']==3

def test_checkpoint_resume(cp):
    with pytest.raises(ValueError):checkpoint_resume(None,None,{'indexed':0,'next_after':None,'finished':True,'task':None})

def test_import_batches(cp):
    with pytest.raises(ValueError):list(import_batches(None,None,max_batches=0))

def test_import_report(cp):
    with pytest.raises(ValueError):import_report(None,None,max_batches=0)

def test_require_finished(cp):
    with pytest.raises(RuntimeError):require_finished([cp])
