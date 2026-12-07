import pytest
from pyweb.storage_workflows import *
@pytest.fixture
def s(tmp_path):
    disk=LocalStorage(tmp_path)
    disk.put('base',b'hello')
    disk.put('base.json',b'{"x":1}')
    disk.make_directory('empty')
    return disk

def test_put_text(s):
    assert s.put_text('a','hello') is None and s.get('a')==b'hello'

def test_get_text(s):
    assert s.get_text('base')=='hello'

def test_put_json(s):
    assert s.put_json('a.json',{'x':1}) is None and s.exists('a.json')

def test_get_json(s):
    assert s.get_json('base.json')=={'x':1}

def test_checksum(s):
    assert s.checksum('base')==hashlib.sha256(b'hello').hexdigest()

def test_chunks(s):
    assert list(s.chunks('base',2))==[b'he',b'll',b'o']

def test_make_directory(s):
    assert s.make_directory('new') is None and 'new' in s.directories()

def test_remove_directory(s):
    assert s.remove_directory('empty') is None and 'empty' not in s.directories()

def test_directories(s):
    assert s.directories()==['empty']

def test_size(s):
    assert s.size('base')==5

def test_last_modified(s):
    assert s.last_modified('base')>0

def test_copy_to(s):
    assert s.copy_to('base',s,'copy',max_bytes=5)==5 and s.get('copy')==b'hello'
