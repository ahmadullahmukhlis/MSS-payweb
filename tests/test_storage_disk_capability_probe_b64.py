import pytest
import hashlib,io
from pyweb.filesystem import Storage
from pyweb.storage_disk_capability_probe import verify_storage
@pytest.fixture
def disk(tmp_path):return Storage(tmp_path)
def run(disk,**kw):return verify_storage(disk,name_factory=lambda:'probe-test',**kw)

def test_contract_1(disk):
    assert run(disk,payload=b'abc')=={'bytes':3,'sha256':hashlib.sha256(b'abc').hexdigest()}

def test_contract_2(disk):
    run(disk);assert not disk.exists('probe-test')

def test_contract_3(disk):
    disk.put('probe-test',b'old')
    with pytest.raises(RuntimeError):run(disk)
    assert disk.get('probe-test')==b'old'

def test_contract_4(disk):
    with pytest.raises(ValueError):run(disk,payload=b'')

def test_contract_5(disk):
    with pytest.raises(ValueError):run(disk,payload=b'x'*65537)

def test_contract_6(disk):
    with pytest.raises(ValueError):verify_storage(disk,name_factory=lambda:'probe-../a')

def test_contract_7(disk):
    with pytest.raises(ValueError):verify_storage(disk,name_factory=lambda:'probe-')

def test_contract_8(disk):
    class Bad(Storage):
        def open_read(self,n):return io.BytesIO(b'wrong')
    d=Bad(disk.root)
    with pytest.raises(RuntimeError):run(d)
    assert not d.exists('probe-test')

def test_contract_9(disk):
    class Race(Storage):
        def put(self,n,data,**kw):
            super().put(n,b'other');raise FileExistsError(n)
    d=Race(disk.root)
    with pytest.raises(FileExistsError):run(d)
    assert d.exists('probe-test')

def test_contract_10(disk):
    assert run(disk,payload=b'x'*65536)['bytes']==65536
