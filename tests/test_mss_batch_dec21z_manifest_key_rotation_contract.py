from pyweb import storage_authenticated_manifest as m
import pytest
keys={'v1':b'a'*32,'v2':b'b'*32}
rows={'a':{'size':1,'sha256':'a'*64}}


def test_manifest_key_id():
    assert m.manifest_key_id('v1')=='v1'

def test_manifest_keyring():
    assert m.manifest_keyring(keys)==keys

def test_keyed_manifest_signer():
    assert m.keyed_manifest_signer(keys,'v1',scope='test').scope=='test'

def test_keyed_manifest_document():
    assert m.keyed_manifest_document(keys,'v1',rows,scope='test')['key_id']=='v1'

def test_keyed_manifest_open():
    assert m.keyed_manifest_open(keys,m.keyed_manifest_document(keys,'v1',rows,scope='test'),scope='test')==rows

def test_keyed_manifest_rotate():
    assert m.keyed_manifest_rotate(keys,m.keyed_manifest_document(keys,'v1',rows,scope='test'),'v2',scope='test')['key_id']=='v2'

def test_keyed_manifest_encode():
    assert m.keyed_manifest_encode(keys,'v1',rows,scope='test').startswith(b'{')

def test_keyed_manifest_decode():
    assert m.keyed_manifest_decode(keys,m.keyed_manifest_encode(keys,'v1',rows,scope='test'),scope='test')==rows

def test_keyed_manifest_require_current():
    assert m.keyed_manifest_require_current(keys,m.keyed_manifest_document(keys,'v1',rows,scope='test'),current_key_id='v1',scope='test')==rows

def test_keyed_manifest_report():
    assert m.keyed_manifest_report(keys,m.keyed_manifest_document(keys,'v1',rows,scope='test'),scope='test')['objects']==1

def test_key_id_tampering():
    shared={'v1':b'a'*32,'v2':b'a'*32}
    doc=m.keyed_manifest_document(shared,'v1',rows,scope='test')
    doc['key_id']='v2'
    with pytest.raises(ValueError): m.keyed_manifest_open(shared,doc,scope='test')
