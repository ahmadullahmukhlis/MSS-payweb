import pytest
from pyweb import livewire_dom as m

def test_browser_asset_names():
    assert len(m.browser_asset_names())==3

def test_browser_asset_source():
    assert m.browser_asset_source('livewire.mjs')

def test_browser_asset_selection():
    assert m.browser_asset_selection(['echo.mjs','livewire.mjs'])==('livewire.mjs','echo.mjs')

def test_browser_asset_manifest():
    assert len(m.browser_asset_manifest(['echo.mjs'])['echo.mjs']['sha256'])==64

def test_browser_asset_status(tmp_path):
    assert m.browser_asset_status(tmp_path,['echo.mjs'])=={'echo.mjs':'missing'}

def test_browser_asset_preflight(tmp_path):
    with pytest.raises(ValueError):m.browser_asset_preflight(tmp_path,['livewire-dom.mjs'])

def test_install_browser_bundle(tmp_path):
    assert m.install_browser_bundle(tmp_path,['livewire.mjs','livewire-dom.mjs'])['created']==('livewire.mjs','livewire-dom.mjs')

def test_require_browser_bundle(tmp_path):
    m.install_browser_bundle(tmp_path,['echo.mjs']);assert 'echo.mjs' in m.require_browser_bundle(tmp_path,['echo.mjs'])

def test_browser_bundle_digest():
    assert m.browser_bundle_digest(['echo.mjs','livewire.mjs'])==m.browser_bundle_digest(['livewire.mjs','echo.mjs'])

def test_install_confirmed_browser_bundle(tmp_path):
    with pytest.raises(ValueError):m.install_confirmed_browser_bundle(tmp_path,['echo.mjs'],expected='bad')
