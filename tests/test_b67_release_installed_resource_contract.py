import hashlib
import pytest
from pyweb.release_installed_resource_contract import verify_resource_checksums
def digest(value): return hashlib.sha256(value).hexdigest()
@pytest.fixture
def root(tmp_path):
    (tmp_path/"a").write_bytes(b"abc")
    (tmp_path/"b").write_bytes(b"de")
    return tmp_path
def check(root,manifest,**kw): return verify_resource_checksums("demo",manifest,root_lookup=lambda _:root,**kw)
def test_match(root): assert check(root,{"a":digest(b"abc")})=={"a":digest(b"abc")}
def test_order(root): assert list(check(root,{"b":digest(b"de"),"a":digest(b"abc")}))==["a","b"]
def test_changed(root):
    with pytest.raises(ValueError): check(root,{"a":digest(b"bad")})
def test_missing(root):
    with pytest.raises(FileNotFoundError): check(root,{"c":digest(b"")})
def test_traversal(root):
    with pytest.raises(ValueError): check(root,{"../a":digest(b"abc")})
def test_alias(root):
    with pytest.raises(ValueError): check(root,{"./a":digest(b"abc")})
def test_bad_hash(root):
    with pytest.raises(ValueError): check(root,{"a":"bad"})
def test_count_limit(root):
    with pytest.raises(ValueError): check(root,{"a":digest(b"abc"),"b":digest(b"de")},maximum=1)
def test_exact_byte_limit(root): assert len(check(root,{"a":digest(b"abc"),"b":digest(b"de")},max_bytes=5))==2
def test_byte_limit(root):
    with pytest.raises(ValueError): check(root,{"a":digest(b"abc"),"b":digest(b"de")},max_bytes=4)
