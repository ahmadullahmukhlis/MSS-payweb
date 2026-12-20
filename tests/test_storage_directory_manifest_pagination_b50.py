import pytest
from pyweb.filesystem import Storage
from pyweb.storage_directory_manifest_pagination import inventory_page
@pytest.fixture
def disk(tmp_path):
    d=Storage(tmp_path)
    for name in ('a','b','sub/c','sub/d'):d.put(name,b'x')
    return d
def names(d,**kw):return [x['name'] for x in inventory_page(d,**kw)['entries']]

def test_all(disk):
    assert names(disk)==['a','b','sub/c','sub/d']

def test_first_page(disk):
    assert inventory_page(disk,limit=2)['next_cursor']=='b'

def test_after(disk):
    assert names(disk,after='b')==['sub/c','sub/d']

def test_terminal(disk):
    assert inventory_page(disk,after='sub/d')['next_cursor'] is None

def test_prefix(disk):
    assert names(disk,prefix='sub/')==['sub/c','sub/d']

def test_nonrecursive(disk):
    assert names(disk,recursive=False)==['a','b']

def test_subdirectory(disk):
    assert names(disk,directory='sub')==['sub/c','sub/d']

def test_metadata(disk):
    assert inventory_page(disk,limit=1)['entries'][0]['size']==1

def test_invalid_cursor(disk):
    with pytest.raises(ValueError):inventory_page(disk,after='a'+chr(10))

def test_invalid_recursion(disk):
    with pytest.raises(ValueError):inventory_page(disk,recursive=1)
