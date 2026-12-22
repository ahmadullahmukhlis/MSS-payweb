from pyweb import storage_checksum_manifest as m
import io
import pytest
def row(data):
    return {'size':len(data),'sha256':m.hashlib.sha256(data).hexdigest()}
a={'a':row(b'a'),'b':row(b'b')}
b={'b':row(b'c'),'c':row(b'd')}
class Storage:
    def open_read(self,name):
        return io.BytesIO({'a':b'a','b':b'c'}[name])

def test_manifest_subset_digest():
    assert m.manifest_subset_digest(a,['a'])==m.manifest_digest({'a':a['a']})

def test_manifest_require_digest():
    assert m.manifest_require_digest(a,m.manifest_digest(a))==a

def test_manifest_delta():
    assert m.manifest_delta(a,b)['remove']==['a']

def test_manifest_apply_delta():
    assert m.manifest_apply_delta(a,m.manifest_delta(a,b))==b

def test_manifest_transfer_budget():
    assert m.manifest_transfer_budget(a,b,3)==1

def test_manifest_verify_entry():
    assert m.manifest_verify_entry(Storage(),'a',a['a'])

def test_manifest_require_storage():
    assert m.manifest_require_storage(Storage(),{'a':a['a']})==m.manifest_digest({'a':a['a']})

def test_manifest_content_index():
    assert m.manifest_content_index(a)[(a['a']['sha256'],1)]==('a',)

def test_manifest_reuse_plan():
    assert m.manifest_reuse_plan(a,{'copy':a['a']})=={'copy':'a'}

def test_manifest_reconcile_report():
    assert m.manifest_reconcile_report(a,b)['transfer_bytes']==2

