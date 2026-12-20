import pytest
from pyweb.storage_workflows import LocalStorage
@pytest.fixture
def disk(tmp_path):
    d=LocalStorage(tmp_path);d.put('base',b'abc');return d

def test_contract_1(disk):
    assert disk.put_text('a','é',max_bytes=2) is None and disk.get_text('a',max_bytes=2)=='é'

def test_contract_2(disk):
    with pytest.raises(ValueError):disk.put_text('base','é',max_bytes=1)
    assert disk.get('base')==b'abc'

def test_contract_3(disk):
    with pytest.raises(FileExistsError):disk.put_text('base','new',overwrite=False)

def test_contract_4(disk):
    with pytest.raises(ValueError):disk.get_text('base',max_bytes=2)

def test_contract_5(disk):
    assert disk.put_json('a',{'x':1},max_bytes=8) is None and disk.get_json('a',max_bytes=8)=={'x':1}

def test_contract_6(disk):
    with pytest.raises(ValueError):disk.put_json('base',{'x':1},max_bytes=1)
    assert disk.get('base')==b'abc'

def test_contract_7(disk):
    with pytest.raises(FileExistsError):disk.put_json('base',{},overwrite=False)

def test_contract_8(disk):
    disk.make_directory('a/b');assert disk.directories(recursive=True)==['a','a/b']

def test_contract_9(disk):
    with pytest.raises(FileNotFoundError):disk.make_directory('a/b',parents=False)

def test_contract_10(disk):
    disk.put('target',b'old')
    with pytest.raises(FileExistsError):disk.copy_to('base',disk,'target',overwrite=False)
    assert disk.get('target')==b'old'
