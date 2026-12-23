import pytest
from pyweb import scout_delete_batch as d
from pyweb.scout import MeiliEngine
from unittest.mock import Mock
@pytest.fixture
def e():
    engine=object.__new__(MeiliEngine)
    engine.index='products';engine._call=Mock();engine._task=Mock(return_value=7)
    return engine

def test_deletion_keys(e):
    assert d.deletion_keys(['a','b'])==('a','b')

def test_deletion_plan(e):
    assert d.deletion_plan(e,['a'])['index']=='products'

def test_deletion_digest(e):
    assert len(d.deletion_digest(e,['a']))==64

def test_authorize_deletion(e):
    with pytest.raises(PermissionError):d.authorize_deletion(e,'u',['a'],lambda *a:False)

def test_delete_confirmed(e):
    assert d.delete_confirmed(e,'u',['a'],lambda *a:True,expected=d.deletion_digest(e,['a']))==7

def test_deletion_batches(e):
    assert d.deletion_batches(['a','b'],size=1)==(('a',),('b',))

def test_deletion_missing(e):
    assert d.deletion_missing(['a','b'],['a'])==('b',)

def test_deletion_report(e):
    assert d.deletion_report(['a','b'],['a'])['completed']==1

def test_delete_batches(e):
    assert d.delete_batches(e,'u',['a','b'],lambda *a:True,size=1)==(7,7)

def test_require_deletion_complete(e):
    with pytest.raises(RuntimeError):d.require_deletion_complete(['a','b'],['a'])
