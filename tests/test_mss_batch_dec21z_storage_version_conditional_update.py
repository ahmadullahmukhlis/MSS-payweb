from pyweb import storage_object_version_condition as m
from threading import RLock
import hashlib,io
import pytest
def sha(v): return hashlib.sha256(v).hexdigest()
class Disk:
    def __init__(self): self.data={'a':b'old'}
    def open_read(self,name): return io.BytesIO(self.data[name])
    def put(self,name,data): self.data[name]=data

def test_object_version_token():
    assert m.object_version_token(b'old')==sha(b'old')

def test_conditional_snapshot():
    assert m.conditional_snapshot(Disk(),'a')['bytes']==3

def test_version_unchanged():
    assert m.version_unchanged(m.conditional_snapshot(Disk(),'a'),sha(b'old'))

def test_conditional_transform_report():
    assert m.conditional_transform_report(Disk(),'a',sha(b'old'),lambda v:b'new',lock=RLock())['applied']

def test_conditional_prepend():
    assert m.conditional_prepend(Disk(),'a',b'x',sha(b'old'),lock=RLock())['sha256']==sha(b'xold')

def test_conditional_slice():
    assert m.conditional_slice(Disk(),'a',0,2,sha(b'old'),lock=RLock())['sha256']==sha(b'ol')

def test_conditional_patch():
    assert m.conditional_patch(Disk(),'a',1,b'X',sha(b'old'),lock=RLock())['sha256']==sha(b'oXd')

def test_conditional_transform_authorized():
    assert m.conditional_transform_authorized(Disk(),'a',sha(b'old'),lambda v:v,actor='a',authorize=lambda *a:True,lock=RLock())['reason']=='unchanged'

def test_conditional_require_applied():
    assert m.conditional_require_applied({'applied':True,'sha256':sha(b'x')})==sha(b'x')

def test_conditional_replace_report():
    assert m.conditional_replace_report(Disk(),'a',b'old',sha(b'old'),lock=RLock())['reason']=='unchanged'

def test_conflict_no_write():
    d=Disk()
    report=m.conditional_replace_report(d,'a',b'new',sha(b'wrong'),lock=RLock())
    assert report['reason']=='conflict' and d.data['a']==b'old'
