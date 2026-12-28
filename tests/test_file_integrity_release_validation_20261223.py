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


def test_verify_relative_manifest_and_reject_tampering(root):
    manifest=f.relative_manifest(root,["a"])
    assert f.verify_relative_manifest(root,manifest)
    (root/"a").write_bytes(b"xyz")
    assert not f.verify_relative_manifest(root,manifest)
    with pytest.raises(ValueError,match="verification failed"):
        f.require_relative_manifest(root,manifest)
    with pytest.raises(ValueError):
        f.read_manifest_file(root,manifest,"a")

@pytest.mark.parametrize("name",["../a","/a","./a","nested//a","nested/../a","a\\b"])
def test_manifest_rejects_noncanonical_paths(root,name):
    row=f.relative_manifest(root,["a"])["a"]
    with pytest.raises(ValueError):
        f.validate_relative_manifest({name:row})
    assert not f.verify_relative_manifest(root,{name:row})

def test_manifest_rejects_bad_metadata_and_budget(root):
    manifest=f.relative_manifest(root,["a"])
    for row in ({"size":True,"sha256":manifest["a"]["sha256"]},
                {"size":3,"sha256":"invalid"},
                {"size":-1,"sha256":manifest["a"]["sha256"]}):
        with pytest.raises(ValueError):
            f.validate_relative_manifest({"a":row})
    with pytest.raises(ValueError,match="budget"):
        f.manifest_require_budget(manifest,2)
    assert not f.verify_relative_manifest(root,manifest,maximum_bytes=2)
    assert f.validate_relative_manifest({})=={}
