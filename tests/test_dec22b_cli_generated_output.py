import pytest
from pyweb.cli_generated_output import *
@pytest.fixture
def root(tmp_path):
    (tmp_path/"a.py").write_text("def f():\n    return 1\n")
    return tmp_path
def test_files(root):assert generated_python_files(["a.py"],root=root)==("a.py",)
def test_source(root):assert b"def f" in generated_python_source("a.py",root=root)
def test_ast(root):assert generated_python_ast("a.py",root=root).body
def test_report(root):assert generated_syntax_report(["a.py"],root=root)["a.py"]["valid"]
def test_gate(root):
    (root/"a.py").write_text("def")
    with pytest.raises(ValueError):require_generated_syntax(["a.py"],root=root)
def test_defs(root):assert generated_definitions("a.py",root=root)==("f",)
def test_require(root):
    with pytest.raises(ValueError):generated_require_definitions("a.py",["g"],root=root)
def test_changes():assert generated_manifest_changes({"a":1},{"a":2})["changed"]==("a",)
def test_verify(root):assert generated_verify_manifest(generated_manifest(["a.py"],root=root),root=root)["changed"]==()
def test_release(root):assert generated_release_report(["a.py"],root=root)["count"]==1
