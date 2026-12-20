import pytest
from pyweb.filesystem import Storage
from pyweb.storage_bounded_text_codec import TextDisk
def test_contract_1(tmp_path):
    d=TextDisk(Storage(tmp_path));d.put('a','hello');assert d.get('a')=='hello'

def test_contract_2(tmp_path):
    d=TextDisk(Storage(tmp_path),max_bytes=2);d.put('a','é');assert d.get('a')=='é'

def test_contract_3(tmp_path):
    with pytest.raises(ValueError):TextDisk(Storage(tmp_path),max_bytes=1).put('a','é')

def test_contract_4(tmp_path):
    d=TextDisk(Storage(tmp_path));d.put('a','',overwrite=False);assert d.get('a')==''

def test_contract_5(tmp_path):
    d=TextDisk(Storage(tmp_path));d.put('a','old')
    with pytest.raises(FileExistsError):d.put('a','new',overwrite=False)
    assert d.get('a')=='old'

def test_contract_6(tmp_path):
    with pytest.raises(ValueError):TextDisk(Storage(tmp_path)).put('a','x',overwrite=1)

def test_contract_7(tmp_path):
    with pytest.raises(TypeError):TextDisk(Storage(tmp_path)).put('a',b'x')

def test_contract_8(tmp_path):
    with pytest.raises(UnicodeError):TextDisk(Storage(tmp_path)).put('a',chr(0xd800))

def test_contract_9(tmp_path):
    s=Storage(tmp_path);s.put('a',b'abc')
    with pytest.raises(ValueError):TextDisk(s,max_bytes=2).get('a')

def test_contract_10(tmp_path):
    s=Storage(tmp_path);s.put('a',bytes([255]))
    with pytest.raises(UnicodeError):TextDisk(s).get('a')
