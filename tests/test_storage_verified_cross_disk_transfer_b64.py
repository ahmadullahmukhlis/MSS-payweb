import pytest
import hashlib
from pyweb.filesystem import Storage
from pyweb.storage_verified_cross_disk_transfer import transfer
@pytest.fixture
def disks(tmp_path):
    a,b=Storage(tmp_path/'a'),Storage(tmp_path/'b')
    a.put('src',b'abc');return a,b
def run(disks,**kw):
    a,b=disks
    options={'expected_sha256':hashlib.sha256(b'abc').hexdigest(),'max_bytes':3,**kw}
    return transfer(a,b,'src','dest',**options)

def test_contract_1(disks):
    assert run(disks,expected_size=3)==3 and disks[1].get('dest')==b'abc'

def test_contract_2(disks):
    assert run(disks,expected_sha256=hashlib.sha256(b'abc').hexdigest().upper())==3

def test_contract_3(disks):
    disks[1].put('dest',b'old')
    with pytest.raises(ValueError):run(disks,expected_size=2)
    assert disks[1].get('dest')==b'old'

def test_contract_4(disks):
    with pytest.raises(ValueError):run(disks,max_bytes=4,expected_size=4)
    assert not disks[1].exists('dest')

def test_contract_5(disks):
    with pytest.raises(ValueError):run(disks,max_bytes=2)

def test_contract_6(disks):
    with pytest.raises(ValueError):run(disks,expected_sha256='0'*64)
    assert not disks[1].exists('dest')

def test_contract_7(disks):
    disks[1].put('dest',b'old')
    with pytest.raises(FileExistsError):run(disks,overwrite=False)
    assert disks[1].get('dest')==b'old'

def test_contract_8(disks):
    assert run(disks,overwrite=False)==3

def test_contract_9(disks):
    with pytest.raises(ValueError):run(disks,expected_size=True)

def test_contract_10(disks):
    with pytest.raises(ValueError):run(disks,overwrite=1)
