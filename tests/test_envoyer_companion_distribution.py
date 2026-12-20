import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/envoyer/src"))
    return importlib.import_module("mss_pyweb_envoyer")
@pytest.fixture
def releases(pkg,tmp_path):
    d=tmp_path/"releases";d.mkdir()
    for n in ("b","a"):(d/n).mkdir()
    return pkg.Releases(tmp_path)
def test_empty_active(pkg,releases):assert pkg.release_inventory(releases)["active"] is None
def test_sorted(pkg,releases):assert [x["name"] for x in pkg.release_inventory(releases)["releases"]]==["a","b"]
def test_active(pkg,releases):
    releases.activate("a",check=lambda _:True)
    assert pkg.release_inventory(releases)["releases"][0]["active"]
def test_switch(pkg,releases):
    releases.activate("a",check=lambda _:True);releases.activate("b",check=lambda _:True)
    assert pkg.release_inventory(releases)["active"]=="b"
def test_files(pkg,releases):
    (releases.releases/"file").write_text("x")
    assert len(pkg.release_inventory(releases)["releases"])==2
def test_symlink(pkg,releases):
    (releases.releases/"alias").symlink_to(releases.target("a"))
    assert len(pkg.release_inventory(releases)["releases"])==2
def test_invalid_name(pkg,releases):
    (releases.releases/"bad name").mkdir()
    assert len(pkg.release_inventory(releases)["releases"])==2
def test_budget(pkg,releases):
    with pytest.raises(ValueError):pkg.release_inventory(releases,maximum=1)
def test_boolean(pkg,releases):
    with pytest.raises(ValueError):pkg.release_inventory(releases,maximum=True)
def test_deploy(pkg,releases):
    releases.activate("a",check=lambda _:True)
    with pytest.raises(RuntimeError,match="previous release restored"):
        pkg.deploy(releases,"b",prepare=lambda _:True,restart=lambda _:True,healthy=lambda p:p.name=="a")
    assert pkg.release_inventory(releases)["active"]=="a"
