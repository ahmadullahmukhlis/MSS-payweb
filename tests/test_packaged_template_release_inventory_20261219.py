import pytest
from pyweb import template_loader as m
def root(tmp_path,monkeypatch):
    monkeypatch.setattr(m,"_ROOT",tmp_path)
    base=tmp_path/"application";base.mkdir()
    (base/"dot_env.tmpl").write_text("PORT=8080")
    (base/"main.py.tmpl").write_text("print(1)")
    return base

def test_validate_selection():
    with pytest.raises(ValueError):m.validate_selection("frontends","../x")

def test_template_base(tmp_path,monkeypatch):
    base=root(tmp_path,monkeypatch);assert m.template_base("application")==base

def test_output_path():
    assert m.output_path("config/dot_env.tmpl")=="config/.env"

def test_checked_templates(tmp_path,monkeypatch):
    root(tmp_path,monkeypatch);assert m.checked_templates("application")[".env"]=="PORT=8080"

def test_template_manifest():
    assert m.template_manifest({"a":"é"})["a"]["bytes"]==2

def test_template_report(tmp_path,monkeypatch):
    root(tmp_path,monkeypatch);assert m.template_report("application")["count"]==2

def test_verify_template_manifest(tmp_path,monkeypatch):
    root(tmp_path,monkeypatch)
    with pytest.raises(ValueError):m.verify_template_manifest("application",{})

def test_template_release_changes():
    assert m.template_release_changes({"a":1},{"a":2})["changed"]==("a",)

def test_select_templates(tmp_path,monkeypatch):
    root(tmp_path,monkeypatch);assert tuple(m.select_templates("application",[".env"]))==(".env",)

def test_require_template_files(tmp_path,monkeypatch):
    root(tmp_path,monkeypatch)
    with pytest.raises(ValueError):m.require_template_files("application",["missing"])
