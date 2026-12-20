import pytest
from pyweb.scout_import import ModelImport
from pyweb.scout_import_checkpoint import import_checkpoint
class Importer(ModelImport):
    def __init__(self,result):self.engine=object();self.result=result
    def batch(self,principal,*,after,limit):return self.result
def run(result=None,**kw):
    opts=dict(after=3,limit=2,wait=lambda *a:True);opts.update(kw)
    return import_checkpoint(Importer({'count':2,'task':7,'next_after':9} if result is None else result),1,**opts)

def test_valid_cursor():
    assert run()['next_after']==9

def test_terminal_batch():
    assert run({'count':1,'task':7,'next_after':None})['finished']

def test_empty():
    assert run({'count':0,'task':None,'next_after':None},wait=lambda *a:pytest.fail('wait'))['indexed']==0

def test_stale():
    with pytest.raises(ValueError):run({'count':2,'task':7,'next_after':3})

def test_short_cursor():
    with pytest.raises(ValueError):run({'count':1,'task':7,'next_after':9})

def test_negative_ack():
    with pytest.raises(RuntimeError):run(wait=lambda *a:False)

def test_legacy_wait():
    assert run(wait=lambda *a:None)['indexed']==2

def test_strict_ack():
    with pytest.raises(RuntimeError):run(wait=lambda *a:None,require_ack=True)

def test_strict_success():
    assert run(require_ack=True)['next_after']==9

def test_invalid_task():
    with pytest.raises(ValueError):run({'count':2,'task':True,'next_after':9})
