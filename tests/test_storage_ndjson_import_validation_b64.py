import pytest
from pyweb.filesystem import Storage
from pyweb.storage_ndjson_import_validation import read_records
@pytest.fixture
def disk(tmp_path):return Storage(tmp_path)
def run(disk,raw,**kw):
    disk.put('a',raw);return list(read_records(disk,'a',**kw))

def test_contract_1(disk):
    assert run(disk,b'{"x":1}'+bytes([10]),required=['x'])==[{'x':1}]

def test_contract_2(disk):
    with pytest.raises(ValueError):run(disk,b'{}',required=['x'])

def test_contract_3(disk):
    with pytest.raises(ValueError):run(disk,b'{"x":1,"x":2}')

def test_contract_4(disk):
    with pytest.raises(ValueError):run(disk,b'{"x":{"a":1,"a":2}}')

def test_contract_5(disk):
    with pytest.raises(ValueError):run(disk,b'{"x":NaN}')

def test_contract_6(disk):
    with pytest.raises(ValueError):run(disk,b'{"x":1e999}')

def test_contract_7(disk):
    assert run(disk,b'{}')==[{}]

def test_contract_8(disk):
    with pytest.raises(ValueError):run(disk,b'{}',require_newline=True)

def test_contract_9(disk):
    assert run(disk,b'{}'+bytes([10]),require_newline=True,max_bytes=3)==[{}]

def test_contract_10(disk):
    with pytest.raises(ValueError):run(disk,b'{}'+bytes([10])+b'{}',max_bytes=3)
