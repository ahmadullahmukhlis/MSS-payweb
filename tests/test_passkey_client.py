from pathlib import Path
import pytest
from pyweb.passkey_client import install
from pyweb.scaffold import new_project
from pyweb.template_loader import template_files
from pyweb.cli import main


def test_generated_client_and_route(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    root = new_project('demo','html')
    source = (root/'public/pyweb-passkeys.js').read_text()
    assert source == template_files('application')['public/pyweb-passkeys.js']
    assert 'export async function enrollPasskey' in source
    assert 'export async function signInWithPasskey' in source
    assert 'export async function removePasskey' in source
    assert 'localStorage' not in source
    assert '/pyweb/passkeys.js' in (root/'routes/web.py').read_text()


def test_install_exclusive(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    Path('main.py').touch()
    assert main(['passkeys:install']) == 0
    path = Path('public/pyweb-passkeys.js')
    original = path.read_text()
    with pytest.raises(SystemExit):
        main(['passkeys:install'])
    assert path.read_text() == original
