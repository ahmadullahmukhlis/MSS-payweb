import pytest
from pyweb import file_integrity as f
@pytest.fixture
def root(tmp_path):
    (tmp_path/"a").write_bytes(b"abc")
    return tmp_path

def test_validate_relative_manifest(root):
    assert f.validate_relative_manifest(f.relative_manifest(root,['a']))['a']['size']==3

def test_relative_manifest_size(root):
    assert f.relative_manifest_size(f.relative_manifest(root,['a']))==3

def test_manifest_select(root):
    assert tuple(f.manifest_select(f.relative_manifest(root,['a']),['a']))==('a',)

def test_manifest_require_budget(root):
    assert f.manifest_require_budget(f.relative_manifest(root,['a']),3)['a']['size']==3

def test_manifest_merge(root):
    m=f.relative_manifest(root,['a'])
    assert f.manifest_merge(m,m)==m

def test_manifest_verify_digest(root):
    m=f.relative_manifest(root,['a'])
    assert f.manifest_verify_digest(m,f.manifest_digest(m))

def test_require_relative_manifest(root):
    m=f.relative_manifest(root,['a'])
    assert f.require_relative_manifest(root,m)==m

def test_manifest_changed_files(root):
    m=f.relative_manifest(root,['a'])
    (root/'a').write_bytes(b'x')
    assert f.manifest_changed_files(root,m)==('a',)

def test_verify_ranges(root):
    assert f.verify_ranges(root/'a',[(0,3)],[f.digest_bytes(b'abc')])

def test_read_manifest_file(root):
    assert f.read_manifest_file(root,f.relative_manifest(root,['a']),'a')==b'abc'
