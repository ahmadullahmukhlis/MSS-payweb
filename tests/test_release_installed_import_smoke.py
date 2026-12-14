import pytest
from pyweb.release_installed_import_smoke import smoke_import
def test_import(tmp_path):
    assert smoke_import(["json","pathlib"],cwd=tmp_path)
    assert not smoke_import(["mss_missing_test_module_123"],cwd=tmp_path)
    with pytest.raises(ValueError):smoke_import(["bad;command"],cwd=tmp_path)
