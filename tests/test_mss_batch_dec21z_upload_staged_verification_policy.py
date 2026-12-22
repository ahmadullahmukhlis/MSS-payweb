import hashlib
from pyweb import storage_upload_digest_validation as m
import pytest
raw=b'abc'
expected={'bytes':3,'sha256':hashlib.sha256(raw).hexdigest()}
class Store:
    def __init__(self): self.data={}
    def put_stream(self,name,chunks,**options):
        self.data[name]=b''.join(chunks);return name

def test_upload_validate_manifest():
    assert m.upload_validate_manifest(expected)==expected

def test_upload_manifest_inventory():
    assert m.upload_manifest_inventory({'a':expected})=={'a':expected}

def test_upload_manifest_total():
    assert m.upload_manifest_total({'a':expected})==3

def test_upload_manifest_difference():
    assert m.upload_manifest_difference({}, {'a':expected})['added']==('a',)

def test_upload_stage_report():
    assert m.upload_stage_report([raw],expected)['manifest']==expected

def test_upload_stage_commit():
    assert m.upload_stage_commit(Store(),'a',m.upload_stage_report([raw],expected))=='a'

def test_upload_authorize_manifest():
    assert m.upload_authorize_manifest({'a':expected},actor=1,authorize=lambda *v:True)=={'a':expected}

def test_upload_stage_authorized():
    assert m.upload_stage_authorized('a',[raw],expected,actor=1,authorize=lambda *v:True)['data']==raw

def test_upload_batch_verify_bytes():
    assert m.upload_batch_verify_bytes({'a':raw},{'a':expected})=={'a':raw}

def test_upload_batch_admission_report():
    assert m.upload_batch_admission_report({'a':raw},{'a':expected})=={'objects':1,'bytes':3,'verified':True}

def test_tampered_stage():
    store=Store()
    with pytest.raises(ValueError): m.upload_stage_commit(store,'a',{'data':b'bad','manifest':expected})
    assert store.data=={}
