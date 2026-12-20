import importlib,re
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/echo/src"))
    return importlib.import_module("mss_pyweb_echo")
def test_install(pkg,tmp_path):assert pkg.install_echo(tmp_path)==tmp_path/"echo.mjs"
def test_digest(pkg):assert re.fullmatch("[0-9a-f]{64}",pkg.client_digest())
def test_verify(pkg,tmp_path):
    pkg.install_echo(tmp_path)
    assert pkg.verify_client(tmp_path)["sha256"]==pkg.client_digest()
def test_size(pkg,tmp_path):
    p=pkg.install_echo(tmp_path)
    assert pkg.verify_client(tmp_path)["bytes"]==p.stat().st_size
def test_no_overwrite(pkg,tmp_path):
    p=pkg.install_echo(tmp_path)
    with pytest.raises(FileExistsError):pkg.install_echo(tmp_path)
    assert p.exists()
def test_modified(pkg,tmp_path):
    pkg.install_echo(tmp_path).write_text("modified")
    with pytest.raises(ValueError):pkg.verify_client(tmp_path)
def test_missing(pkg,tmp_path):
    with pytest.raises(FileNotFoundError):pkg.verify_client(tmp_path)
def test_budget(pkg,tmp_path):
    pkg.install_echo(tmp_path)
    with pytest.raises(ValueError):pkg.verify_client(tmp_path,max_bytes=1)
def test_symlink(pkg,tmp_path):
    p=tmp_path/"other";p.mkdir();target=pkg.install_echo(p)
    (tmp_path/"echo.mjs").symlink_to(target)
    with pytest.raises(ValueError):pkg.verify_client(tmp_path)
def test_invalid_budget(pkg,tmp_path):
    with pytest.raises(ValueError):pkg.verify_client(tmp_path,max_bytes=True)
