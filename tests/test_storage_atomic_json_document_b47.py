import pytest
from pyweb.filesystem import Storage
from pyweb.storage_atomic_json_document import JsonDocuments
def test_contract_1(tmp_path):
    d=JsonDocuments(Storage(tmp_path));d.put('a',{'x':'é'});assert d.get('a')=={'x':'é'}

def test_contract_2(tmp_path):
    s=Storage(tmp_path);s.put('a',b'{"x":1,"x":2}')
    with pytest.raises(ValueError):JsonDocuments(s).get('a')

def test_contract_3(tmp_path):
    s=Storage(tmp_path);s.put('a',b'{"x":NaN}')
    with pytest.raises(ValueError):JsonDocuments(s).get('a')

def test_contract_4(tmp_path):
    s=Storage(tmp_path);s.put('a',b'1e999')
    with pytest.raises(ValueError):JsonDocuments(s).get('a')

def test_contract_5(tmp_path):
    with pytest.raises(ValueError):JsonDocuments(Storage(tmp_path)).put('a',{1:'x'})

def test_contract_6(tmp_path):
    d=JsonDocuments(Storage(tmp_path));d.put('a',1)
    with pytest.raises(FileExistsError):d.put('a',2,overwrite=False)
    assert d.get('a')==1

def test_contract_7(tmp_path):
    with pytest.raises(ValueError):JsonDocuments(Storage(tmp_path),max_bytes=1).put('a','long')

def test_contract_8(tmp_path):
    d=JsonDocuments(Storage(tmp_path));d.put('a',None,overwrite=False);assert d.get('a') is None

def test_contract_9(tmp_path):
    s=Storage(tmp_path);s.put('a','{}' .encode('utf-16'))
    with pytest.raises(UnicodeError):JsonDocuments(s).get('a')

def test_contract_10(tmp_path):
    v=[]
    for _ in range(66):v=[v]
    with pytest.raises(ValueError):JsonDocuments(Storage(tmp_path)).put('a',v)
