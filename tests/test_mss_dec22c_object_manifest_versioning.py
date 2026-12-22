from pyweb import filesystem_object_manifest as m
import pytest
a=m.manifest_entry_from_bytes('a',b'a')
b=m.manifest_entry_from_bytes('b',b'b')
c=m.manifest_entry_from_bytes('a',b'c')

def test_manifest_canonical_documents():
    assert m.manifest_canonical_documents([b,a])[0]['key']=='a'

def test_manifest_fingerprint():
    assert m.manifest_fingerprint([a,b])==m.manifest_fingerprint([b,a])

def test_manifest_require_fingerprint():
    assert m.manifest_require_fingerprint([a],m.manifest_fingerprint([a]))==(a,)

def test_manifest_revision():
    assert m.manifest_revision([a],[c,b])['put']==(b,c)

def test_manifest_apply_revision():
    assert set(m.manifest_apply_revision([a],m.manifest_revision([a],[b,c])))=={b,c}

def test_manifest_require_capacity():
    assert m.manifest_require_capacity([a,b],5)==3

def test_manifest_content_groups():
    assert m.manifest_content_groups([a])[(a.digest,1)]==('a',)

def test_manifest_duplicate_bytes():
    assert m.manifest_duplicate_bytes([a,m.ManifestEntry('copy',a.size,a.digest)])==1

def test_manifest_verify_inventory():
    assert m.manifest_verify_bytes_inventory([a],lambda k:b'a')==()

def test_manifest_require_inventory():
    assert m.manifest_require_inventory([a],lambda k:b'a')==m.manifest_fingerprint([a])
