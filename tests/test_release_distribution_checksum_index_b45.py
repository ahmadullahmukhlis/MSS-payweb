import pytest
import hashlib
from pyweb.release_distribution_checksum_index import distribution_checksums
def file(p,n='a.whl',data=b'abc'):
    (p/n).write_bytes(data)

def test_checksum(tmp_path):
    file(tmp_path);assert distribution_checksums(tmp_path)=={'a.whl':hashlib.sha256(b'abc').hexdigest()}

def test_sdist(tmp_path):
    file(tmp_path,'a.tar.gz');assert 'a.tar.gz' in distribution_checksums(tmp_path)

def test_sorted(tmp_path):
    file(tmp_path,'z.whl');file(tmp_path,'a.whl');assert list(distribution_checksums(tmp_path))==['a.whl','z.whl']

def test_ignored_file(tmp_path):
    file(tmp_path);file(tmp_path,'notes.txt');assert len(distribution_checksums(tmp_path))==1

def test_file_cap(tmp_path):
    file(tmp_path);file(tmp_path,'b.whl')
    with pytest.raises(ValueError):distribution_checksums(tmp_path,max_files=1)

def test_aggregate_cap(tmp_path):
    file(tmp_path);file(tmp_path,'b.whl')
    with pytest.raises(ValueError):distribution_checksums(tmp_path,max_total_bytes=5)

def test_exact_aggregate(tmp_path):
    file(tmp_path);file(tmp_path,'b.whl');assert len(distribution_checksums(tmp_path,max_total_bytes=6))==2

def test_single_cap(tmp_path):
    file(tmp_path)
    with pytest.raises(ValueError):distribution_checksums(tmp_path,max_bytes=2)

def test_empty(tmp_path):
    file(tmp_path,data=b'')
    with pytest.raises(ValueError):distribution_checksums(tmp_path)

def test_symlink(tmp_path):
    file(tmp_path);(tmp_path/'b.whl').symlink_to(tmp_path/'a.whl')
    with pytest.raises(ValueError):distribution_checksums(tmp_path)
