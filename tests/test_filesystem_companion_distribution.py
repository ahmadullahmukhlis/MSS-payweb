import importlib,hashlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/filesystem/src"))
    return importlib.import_module("mss_pyweb_filesystem")
@pytest.fixture
def disk(pkg,tmp_path):
    d=pkg.Storage(tmp_path);d.put("file",b"hello");return d
def digest(value=b"hello"):return hashlib.sha256(value).hexdigest()
def test_read(pkg,disk):assert pkg.read_verified(disk,"file",sha256=digest())==b"hello"
def test_upper(pkg,disk):assert pkg.read_verified(disk,"file",sha256=digest().upper())==b"hello"
def test_exact(pkg,disk):assert pkg.read_verified(disk,"file",sha256=digest(),max_bytes=5)==b"hello"
def test_limit(pkg,disk):
    with pytest.raises(ValueError):pkg.read_verified(disk,"file",sha256=digest(),max_bytes=4)
def test_mismatch(pkg,disk):
    with pytest.raises(ValueError):pkg.read_verified(disk,"file",sha256=digest(b"wrong"))
def test_bad_digest(pkg,disk):
    with pytest.raises(ValueError):pkg.read_verified(disk,"file",sha256="x")
def test_traversal(pkg,disk):
    with pytest.raises(ValueError):pkg.read_verified(disk,"../file",sha256=digest())
def test_empty(pkg,disk):
    disk.put("empty",b"")
    assert pkg.read_verified(disk,"empty",sha256=digest(b""),max_bytes=0)==b""
def test_bad_reader(pkg):
    with pytest.raises(TypeError):pkg.read_verified(object(),"file",sha256=digest())
def test_named_disk(pkg,tmp_path):
    d=pkg.Disks();d.local("local",tmp_path)
    assert d.disk() is d.disk("local")
