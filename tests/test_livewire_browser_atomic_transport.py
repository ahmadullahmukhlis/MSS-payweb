import pytest
from pyweb.livewire_browser import install
from pyweb.livewire_dom import browser_asset_source

def test_matching_transport_install_is_idempotent(tmp_path):
    target = install(tmp_path)
    assert target.read_bytes() == browser_asset_source("livewire.mjs")
    assert install(tmp_path) == target

def test_modified_transport_is_preserved(tmp_path):
    target = tmp_path / "livewire.mjs"
    target.write_text("custom transport")
    with pytest.raises(FileExistsError):
        install(tmp_path)
    assert target.read_text() == "custom transport"
