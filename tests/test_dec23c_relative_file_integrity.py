from pyweb.relative_file_admission import *
import pytest
@pytest.fixture
def root(tmp_path):
    (tmp_path/"a.txt").write_bytes(b"abc")
    (tmp_path/"b.txt").write_bytes(b"de")
    return tmp_path

def test_admitted_file_sizes(root):
    assert admitted_file_sizes(root,["a.txt"])=={"a.txt":3}

def test_admitted_file_budget(root):
    assert admitted_file_budget(root,["a.txt","b.txt"],maximum_bytes=5)=={"a.txt":3,"b.txt":2}

def test_admitted_file_digest(root):
    assert admitted_file_digest(root,"a.txt")["bytes"]==3

def test_admitted_manifest(root):
    assert len(admitted_manifest(root,["a.txt","b.txt"]))==2

def test_admitted_manifest_verify(root):
    assert admitted_manifest_verify(root,admitted_manifest(root,["a.txt"]))

def test_admitted_read(root):
    assert admitted_read(root,"a.txt")==b"abc"

def test_admitted_read_text(root):
    assert admitted_read_text(root,"a.txt")=="abc"

def test_admitted_authorized_read(root):
    assert admitted_authorized_read(root,"a.txt",actor="u",authorize=lambda *a:True)==b"abc"

def test_admitted_extension_report(root):
    assert admitted_extension_report(root,["a.txt","b.txt"])=={".txt":2}

def test_admitted_manifest_changes(root):
    assert admitted_manifest_changes({},admitted_manifest(root,["a.txt"]))["added"]==("a.txt",)
