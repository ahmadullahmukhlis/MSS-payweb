import pytest
from pyweb import frontend_update

def project(tmp_path,monkeypatch):
    public=tmp_path/"frontend"/"public"
    public.mkdir(parents=True)
    (public.parent/"package.json").write_text("{}")
    (public/"mss-workspace.js").write_bytes(b"old")
    (public/"mss-config.js").write_text("custom")
    monkeypatch.setattr(frontend_update,"template_files",lambda *args:{"mss-reference-logo.b64":"YQ==","mss-config.js":"default","mss-workspace.js":"new","z.js":"new"})
    return public

@pytest.mark.parametrize("external_edit",[False,True])
def test_frontend_rollback(tmp_path,monkeypatch,external_edit):
    public=project(tmp_path,monkeypatch)
    original=frontend_update.atomic_write
    def fail(destination,content):
        if destination.name=="z.js":
            if external_edit:(public/"mss-workspace.js").write_bytes(b"external")
            raise OSError("injected failure")
        return original(destination,content)
    monkeypatch.setattr(frontend_update,"atomic_write",fail)
    with pytest.raises(ValueError if external_edit else OSError):
        frontend_update.update_frontend(tmp_path,apply=True)
    assert (public/"mss-workspace.js").read_bytes()==(b"external" if external_edit else b"old")
    assert not (public/"mss-logo.png").exists()
    assert not (public/"z.js").exists()
    assert (public/"mss-config.js").read_text()=="custom"
