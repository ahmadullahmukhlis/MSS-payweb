import pytest
from pyweb.filesystem import Storage
from pyweb.testing_storage_failure_adapter import FailingStorage
from itertools import repeat
@pytest.fixture
def disk(tmp_path):return Storage(tmp_path)

def test_contract_1(disk):
    f=FailingStorage(disk,operations=['put'],fail_after=1);f.put('a',b'ok')
    with pytest.raises(OSError):f.put('a',b'bad')
    assert disk.get('a')==b'ok'

def test_contract_2(disk):
    f=FailingStorage(disk,operations=['put'],fail_count=1)
    with pytest.raises(OSError):f.put('a',b'bad')
    f.put('a',b'ok');assert disk.get('a')==b'ok'

def test_contract_3(disk):
    f=FailingStorage(disk,operations=['put','get'],fail_after=1);f.put('a',b'ok');assert f.get('a')==b'ok' and f.counts()=={'put':1,'get':1}

def test_contract_4(disk):
    f=FailingStorage(disk,operations=['put'],fail_count=1)
    with pytest.raises(OSError):f.put('a',b'x')
    f.reset()
    with pytest.raises(OSError):f.put('a',b'x')

def test_contract_5(disk):
    f=FailingStorage(disk,operations=['put']);f.counts()['put']=3;assert f.counts()=={'put':0}

def test_contract_6(disk):
    with pytest.raises(ValueError):FailingStorage(disk,operations=repeat('put'))

def test_contract_7(disk):
    with pytest.raises(ValueError):FailingStorage(disk,operations='put')

def test_contract_8(disk):
    with pytest.raises(ValueError):FailingStorage(disk,operations=['put'],fail_after=True)

def test_contract_9(disk):
    with pytest.raises(ValueError):FailingStorage(disk,operations=['put'],fail_count=0)

def test_contract_10(disk):
    f=FailingStorage(disk,operations=[]);f.put('a',b'x');assert f.get('a')==b'x'
