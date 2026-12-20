import pytest
import hashlib
from pyweb.storage_content_addressed import ContentStore
D=hashlib.sha256(b'abc').hexdigest()
def setup(**kw):
    files={};return ContentStore(lambda p,b:files.update({p:b}),files.__getitem__,**kw),files

def test_contract_1():
    s,f=setup();assert s.put_verified(b'abc',D)==D and s.get(D)==b'abc'

def test_contract_2():
    s,f=setup()
    with pytest.raises(ValueError):s.put_verified(b'bad',D)
    assert f=={}

def test_contract_3():
    s,f=setup();assert s.path(D)==f'objects/{D[:2]}/{D}'

def test_contract_4():
    s,f=setup(prefix='tenant-a');assert s.path(D).startswith('tenant-a/')

def test_contract_5():
    with pytest.raises(ValueError):setup(prefix='..')

def test_contract_6():
    with pytest.raises(ValueError):setup(prefix='a'+chr(92)+'b')

def test_contract_7():
    s,f=setup(max_bytes=2)
    with pytest.raises(ValueError):s.put_verified(b'abc',D)
    assert not f

def test_contract_8():
    s,f=setup();s.put(b'abc');f[s.path(D)]=b'bad'
    with pytest.raises(ValueError):s.get(D)

def test_contract_9():
    s,f=setup()
    with pytest.raises(ValueError):s.put_verified(b'abc',D.upper())

def test_contract_10():
    s,f=setup();assert s.get(s.put(b''))==b''
