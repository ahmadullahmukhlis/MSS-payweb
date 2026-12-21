from pyweb import release_installed_resource_contract as m
import pytest
@pytest.fixture
def root(tmp_path):
    (tmp_path/'a.txt').write_bytes(b'a')
    (tmp_path/'b.txt').write_bytes(b'bb')
    return tmp_path
def lookup(root): return lambda package:root

def test_resource_names(root):
    assert m.resource_names(['a.txt'])==('a.txt',)

def test_resource_presence(root):
    assert m.resource_presence('x',['a.txt','c'],root_lookup=lookup(root))=={'a.txt':True,'c':False}

def test_missing_resources(root):
    assert m.missing_resources('x',['c'],root_lookup=lookup(root))==('c',)

def test_read_resource(root):
    assert m.read_resource('x','a.txt',root_lookup=lookup(root))==b'a'

def test_resource_size(root):
    assert m.resource_size('x','b.txt',root_lookup=lookup(root))==2

def test_resource_digest(root):
    assert len(m.resource_digest('x','a.txt',root_lookup=lookup(root)))==64

def test_resource_manifest(root):
    assert len(m.resource_manifest('x',['a.txt','b.txt'],root_lookup=lookup(root)))==2

def test_resource_manifest_changes(root):
    assert m.resource_manifest_changes({'a':'x'},{'a':'y'})['changed']==('a',)

def test_resource_manifest_report(root):
    assert m.resource_manifest_report('x',m.resource_manifest('x',['a.txt'],root_lookup=lookup(root)),root_lookup=lookup(root))['mismatches']==()

def test_require_resource_budget(root):
    assert m.require_resource_budget('x',['a.txt'],root_lookup=lookup(root),max_bytes=1)==('a.txt',)
