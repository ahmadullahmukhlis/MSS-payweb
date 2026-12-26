from pathlib import Path
import pytest
from pyweb.cli_generators import write_plan
from pyweb.cli_generator_manifest import generation_manifest,save_generation_manifest,load_generation_manifest

@pytest.fixture
def root(tmp_path):
    (tmp_path/"main.py").write_text("")
    return tmp_path

def test_parent_overlap(root):
    with pytest.raises(ValueError):write_plan({"app":"x","app/a.py":"x=1"},root)
    assert not (root/"app").exists()

def test_noncanonical_path(root):
    with pytest.raises(ValueError):write_plan({"app//a.py":"x=1"},root)

def test_preflight_compile(root):
    with pytest.raises(SyntaxError):write_plan({"app/a.py":"x=1","app/b.py":"x="},root)
    assert not (root/"app").exists()

def test_existing_destination(root):
    (root/"existing.py").write_text("old")
    with pytest.raises(FileExistsError):write_plan({"a.py":"x=1","existing.py":"x=2"},root)
    assert not (root/"a.py").exists()

def test_rollback_directories(root,monkeypatch):
    original=Path.open
    def fail(path,*args,**kwargs):
        if path.name=="b.py" and args and args[0]=="xb":raise OSError("injected")
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"open",fail)
    with pytest.raises(OSError):write_plan({"app/a.py":"x=1","app/sub/b.py":"x=2"},root)
    assert not (root/"app").exists()

def test_preserve_preexisting_directory(root,monkeypatch):
    (root/"app").mkdir()
    original=Path.open
    def fail(path,*args,**kwargs):
        if path.name=="b.py" and args and args[0]=="xb":raise OSError("injected")
        return original(path,*args,**kwargs)
    monkeypatch.setattr(Path,"open",fail)
    with pytest.raises(OSError):write_plan({"app/a.py":"x=1","app/b.py":"x=2"},root)
    assert (root/"app").is_dir() and not list((root/"app").iterdir())

@pytest.mark.parametrize("destination",["app/a.py","app","app/a.py/review.json"])
def test_manifest_overlap(root,destination):
    value=generation_manifest({"app/a.py":"x=1"},root=root)
    with pytest.raises(ValueError,match="overlaps"):save_generation_manifest(value,root/destination,root=root)
    assert not (root/"app").exists()

def test_exact_utf8_and_manifest(root):
    value=generation_manifest({"a.py":"# café\nx=1\n"},root=root)
    path=root/"review.json"
    save_generation_manifest(value,path,root=root)
    assert load_generation_manifest(path)==value
    assert write_plan({"a.py":value["files"][0]["source"]},root)==[Path("a.py")]
    assert (root/"a.py").read_bytes()=="# café\nx=1\n".encode()
