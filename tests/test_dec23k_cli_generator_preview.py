import json,io
import pytest
from pathlib import Path
from pyweb.cli import main
from pyweb.cli_generator_preview import *
@pytest.fixture
def project(tmp_path,monkeypatch):
    (tmp_path/"main.py").write_text("")
    monkeypatch.chdir(tmp_path)
    return tmp_path
def test_root(project):
    assert preview_root(project)==project
def test_path():
    with pytest.raises(ValueError):preview_path("../main.py")
def test_source():
    assert preview_source("x=1",Path("a.py"))["bytes"]==3
    with pytest.raises(SyntaxError):preview_source("x=",Path("a.py"))
def test_destination(project):
    assert preview_destination(project,Path("main.py"))=="exists"
    assert preview_destination(project,Path("a.py"))=="ready"
def test_plan(project):
    assert preview_plan({"a.py":"x=1"},root=project)["ready"]
    assert not (project/"a.py").exists()
    assert not preview_plan({"a":"text","a/b.py":"x=1"},root=project)["ready"]
def test_generator(project):
    from types import SimpleNamespace
    report=generator_preview("controller",SimpleNamespace(name="OrderController",resource=True),root=project,show_source=True)
    assert report["ready"] and "class OrderController" in report["files"][0]["source"]
def test_conflicts(project):
    assert preview_conflicts(preview_plan({"main.py":"x=1"},root=project))==("main.py",)
def test_digest(project):
    a=preview_plan({"a.py":"x=1"},root=project)
    b=preview_plan({"a.py":"x=2"},root=project)
    assert preview_digest(a)!=preview_digest(b)
def test_json(project):
    assert json.loads(preview_json(preview_plan({"a.py":"x=1"},root=project)))["ready"]
def test_show(project):
    stream=io.StringIO();show_generator_preview(preview_plan({"a.py":"x=1"},root=project),stream=stream)
    assert "no files written" in stream.getvalue()
def test_cli_dry_run(project,capsys):
    assert main(["make:controller","OrderController","--resource","--dry-run","--json"])==0
    report=json.loads(capsys.readouterr().out)
    assert report["ready"] and not (project/"app").exists()
def test_cli_conflict(project,capsys):
    p=project/"app/controllers/OrderController.py";p.parent.mkdir(parents=True);p.write_text("x=1")
    assert main(["make:controller","OrderController","--resource","--dry-run","--json"])==1
    assert not json.loads(capsys.readouterr().out)["ready"]
    assert p.read_text()=="x=1"
