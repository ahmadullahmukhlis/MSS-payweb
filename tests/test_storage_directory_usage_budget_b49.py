import pytest
from pyweb.filesystem import Storage
from pyweb.storage_directory_usage_budget import directory_usage
@pytest.fixture
def disk(tmp_path):
    d=Storage(tmp_path);d.put('a',b'abc');d.put('b',b'de');return d

def test_all(disk):
    assert directory_usage(disk)=={'files':2,'bytes':5,'truncated':False}

def test_file_limit(disk):
    assert directory_usage(disk,max_files=1)=={'files':1,'bytes':3,'truncated':True}

def test_byte_limit(disk):
    assert directory_usage(disk,max_bytes=4)=={'files':1,'bytes':3,'truncated':True}

def test_exact_limit(disk):
    assert not directory_usage(disk,max_files=2,max_bytes=5)['truncated']

def test_zero_budget(disk):
    assert directory_usage(disk,max_bytes=0)['files']==0

def test_temporary_excluded(disk):
    (disk.root/'.pyweb-upload-temp').write_bytes(b'x');assert directory_usage(disk)['bytes']==5

def test_symlink_excluded(disk):
    (disk.root/'c').symlink_to(disk.root/'a');assert directory_usage(disk)['files']==2

def test_nested(disk):
    disk.put('sub/a',b'x');assert directory_usage(disk,'sub')['bytes']==1

def test_bad_directory(disk):
    with pytest.raises(NotADirectoryError):directory_usage(disk,'a')

def test_invalid_budget(disk):
    with pytest.raises(ValueError):directory_usage(disk,max_bytes=True)
