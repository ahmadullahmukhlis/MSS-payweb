import importlib,sys
from pathlib import Path
import pytest
@pytest.fixture
def shell(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/tinker/src"))
    return importlib.import_module("mss_pyweb_tinker.shell")
@pytest.fixture
def root(tmp_path):
    (tmp_path/"main.py").write_text("app='application'\ndb=None\n")
    return tmp_path
def test_app(shell,root):assert shell.namespace(root)["app"]=="application"
def test_project(shell,root):assert shell.namespace(root)["project"].app=="application"
def test_model(shell,root):assert shell.namespace(root)["Model"].__name__=="Model"
def test_no_db(shell,root):assert "migrator" not in shell.namespace(root)
def test_db(shell,root):
    (root/"main.py").write_text("from pyweb import Database\ndb=Database('sqlite://')\n")
    ns=shell.namespace(root)
    assert ns["migrator"].root==root/"database/migrations"
    ns["db"].engine.dispose()
def test_missing(shell,tmp_path):
    with pytest.raises(ValueError):shell.namespace(tmp_path)
def test_symlink(shell,tmp_path):
    p=tmp_path/"other.py";p.write_text("app=None")
    (tmp_path/"main.py").symlink_to(p)
    with pytest.raises(ValueError):shell.namespace(tmp_path)
def test_path_restored(shell,root):
    before=sys.path[:];shell.namespace(root);assert sys.path==before
def test_cli(shell,root,monkeypatch):
    calls=[];monkeypatch.setattr(shell.code,"interact",lambda **kw:calls.append(kw))
    assert shell.main(["--project",str(root)])==0
    assert calls[0]["local"]["app"]=="application"
def test_cli_error(shell,tmp_path):assert shell.main(["--project",str(tmp_path)])==1
