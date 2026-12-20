import pytest
import io,hashlib
from pyweb.filesystem import Storage
from pyweb.storage_quarantine_ingest import ingest
@pytest.fixture
def disk(tmp_path):return Storage(tmp_path)
D=hashlib.sha256(b'abc').hexdigest()
def run(disk,scan=lambda p:True,**kw):return ingest(io.BytesIO(b'abc'),disk,'a',scan,**kw)

def test_contract_1(disk):
    assert run(disk,expected_sha256=D)=={'bytes':3,'sha256':D} and disk.get('a')==b'abc'

def test_contract_2(disk):
    assert run(disk,expected_sha256=D.upper())['sha256']==D

def test_contract_3(disk):
    seen=[]
    with pytest.raises(ValueError):run(disk,lambda p:seen.append(p),expected_sha256='0'*64)
    assert not seen and not disk.exists('a')

def test_contract_4(disk):
    disk.put('a',b'old')
    with pytest.raises(ValueError):run(disk,lambda p:p.write_bytes(b'bad')==3)
    assert disk.get('a')==b'old'

def test_contract_5(disk):
    with pytest.raises(ValueError):run(disk,lambda p:p.write_bytes(b'abcdef')==6)
    assert not disk.exists('a')

def test_contract_6(disk):
    with pytest.raises(PermissionError):run(disk,lambda p:1)

def test_contract_7(disk):
    with pytest.raises(ValueError):run(disk,max_bytes=2)

def test_contract_8(disk):
    assert run(disk,max_bytes=3)['bytes']==3

def test_contract_9(disk):
    with pytest.raises(TypeError):ingest(io.StringIO(''),disk,'a',lambda p:True)

def test_contract_10(disk):
    with pytest.raises(ValueError):run(disk,expected_sha256='bad')
