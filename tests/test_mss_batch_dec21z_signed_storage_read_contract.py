from pyweb import storage_verified_read_snapshot as m
from pyweb.storage_authenticated_manifest import ManifestSigner,signed_manifest
import io,hashlib
import pytest
class Disk:
    def __init__(self): self.data={'a':b'abc','b':b'def'};self.reads=[]
    def open_read(self,name): self.reads.append(name);return io.BytesIO(self.data[name])
signer=ManifestSigner(b'a'*32,scope='test')
entries={k:{'size':3,'sha256':hashlib.sha256(v).hexdigest()} for k,v in Disk().data.items()}
doc=signed_manifest(signer,entries)
allow=lambda *args:True

def test_signed_snapshot_entries():
    assert m.signed_snapshot_entries(signer,doc)==entries

def test_signed_snapshot_names():
    assert m.signed_snapshot_names(signer,doc)==('a','b')

def test_signed_snapshot_require_entry():
    assert m.signed_snapshot_require_entry(signer,doc,'a')==entries['a']

def test_signed_snapshot_read():
    assert m.signed_snapshot_read(Disk(),signer,doc,'a',actor='x',authorize=allow)==b'abc'

def test_signed_snapshot_batch():
    assert m.signed_snapshot_batch(Disk(),signer,doc,actor='x',authorize=allow)==Disk().data

def test_signed_snapshot_select():
    assert m.signed_snapshot_select(signer,doc,['b'])=={'b':entries['b']}

def test_signed_snapshot_read_selection():
    assert m.signed_snapshot_read_selection(Disk(),signer,doc,['a'],actor='x',authorize=allow)=={'a':b'abc'}

def test_signed_snapshot_report():
    assert m.signed_snapshot_report(signer,doc)['bytes']==6

def test_signed_snapshot_attachment():
    assert m.signed_snapshot_attachment(Disk(),signer,doc,'a',filename='a.txt',actor='x',authorize=allow).body==b'abc'

def test_signed_snapshot_verify_all():
    assert m.signed_snapshot_verify_all(Disk(),signer,doc,actor='x',authorize=allow)['a']['bytes']==3

def test_denial_before_reads():
    disk=Disk()
    with pytest.raises(PermissionError): m.signed_snapshot_batch(disk,signer,doc,actor='x',authorize=lambda a,n:n=='a')
    assert not disk.reads
