import pytest
from io import BytesIO
from pyweb.storage_authenticated_manifest import ManifestSigner
def signer(scope='backup',key=b'x'*32): return ManifestSigner(key,scope=scope)
def row(size=1): return {'size':size,'sha256':'a'*64}
class Storage:
    def open_read(self,name): return BytesIO(b'abc')

def test_roundtrip():
    s=signer(); rows={'a':row()}
    assert s.verify(rows,s.sign(rows))

def test_canonical_order():
    s=signer()
    assert s.sign({'a':row(),'b':row()})==s.sign({'b':row(),'a':row()})

def test_tampered_size():
    s=signer()
    assert not s.verify({'a':row(2)},s.sign({'a':row()}))

def test_tampered_filename():
    s=signer()
    assert not s.verify({'b':row()},s.sign({'a':row()}))

def test_wrong_scope():
    assert not signer('other').verify({},signer().sign({}))

def test_wrong_secret():
    assert not signer(key=b'y'*32).verify({},signer().sign({}))

def test_invalid_signature():
    assert not signer().verify({},'invalid')

def test_short_key():
    with pytest.raises(ValueError): signer(key=b'x')

def test_invalid_metadata():
    with pytest.raises(ValueError): signer().sign({'a':row(-1)})

def test_capture():
    s=signer(); data=s.capture(Storage(),['a'])
    assert data['manifest']['a']['size']==3 and s.verify(data['manifest'],data['signature'])
