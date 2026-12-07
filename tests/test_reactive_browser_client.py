from pathlib import Path
import pytest
from pyweb.reactive_client import install
from pyweb.scaffold import new_project


def test_packaged_component_client(tmp_path,monkeypatch):
    monkeypatch.chdir(tmp_path)
    project=new_project('demo','html')
    source=(project/'public/pyweb-components.js').read_text()
    assert 'data-pyweb-action' in source
    assert 'mountComponent' in source
    assert "redirect:'error'" in source
    assert '/pyweb/components.js' in (project/'routes/web.py').read_text()


def test_installer_does_not_overwrite(tmp_path):
    path=install(tmp_path)
    original=path.read_text()
    with pytest.raises(FileExistsError):install(tmp_path)
    assert path.read_text()==original


def test_stateful_client_scaffold_and_install(tmp_path,monkeypatch):
    from pyweb.reactive_client import install_live
    monkeypatch.chdir(tmp_path)
    root=new_project('live_demo','html')
    assert 'mountLive' in (root/'public/pyweb-live.mjs').read_text()
    assert '/pyweb/live.mjs' in (root/'routes/web.py').read_text()
    target=install_live(tmp_path/'existing')
    assert target.read_bytes()==(root/'public/pyweb-live.mjs').read_bytes()
    with pytest.raises(FileExistsError):install_live(tmp_path/'existing')
