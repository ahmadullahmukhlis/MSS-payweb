import pytest
from itertools import repeat
from pyweb.filesystem import Storage
from pyweb.storage_atomic_ndjson_export import export_records
@pytest.fixture
def disk(tmp_path):return Storage(tmp_path)

def test_contract_1(disk):
    assert export_records(disk,'a',[])==0 and disk.get('a')==b''

def test_contract_2(disk):
    assert export_records(disk,'a',[{'x':1}],max_line=8)==8

def test_contract_3(disk):
    with pytest.raises(ValueError):export_records(disk,'a',[{'x':1}],max_line=7)
    assert not disk.exists('a')

def test_contract_4(disk):
    disk.put('a',b'old')
    with pytest.raises(FileExistsError):export_records(disk,'a',[{}],overwrite=False)
    assert disk.get('a')==b'old'

def test_contract_5(disk):
    assert export_records(disk,'a',[{}],overwrite=False)==3

def test_contract_6(disk):
    disk.put('a',b'old')
    with pytest.raises(ValueError):export_records(disk,'a',[{},{}],max_bytes=5)
    assert disk.get('a')==b'old'

def test_contract_7(disk):
    with pytest.raises(ValueError):export_records(disk,'a',repeat({}),max_rows=2)

def test_contract_8(disk):
    with pytest.raises(ValueError):export_records(disk,'a',[{'x':float('nan')}])

def test_contract_9(disk):
    with pytest.raises(ValueError):export_records(disk,'a',[],overwrite=1)

def test_contract_10(disk):
    with pytest.raises(ValueError):export_records(disk,'a',[],max_line=True)
