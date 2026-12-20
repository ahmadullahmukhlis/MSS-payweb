import importlib
from pathlib import Path
import pytest
@pytest.fixture
def pkg(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1]/"packages/forge/src"))
    return importlib.import_module("mss_pyweb_forge")
@pytest.fixture
def site(pkg):return pkg.Site("shop","shop.example.org","/srv/shop","deploy")
def test_default(pkg,site):assert set(pkg.configuration_bundle(site))=={"shop.service","Caddyfile"}
def test_workers(pkg,site):assert len(pkg.configuration_bundle(site,queue_workers=2))==4
def test_scheduler_only(pkg,site):assert set(pkg.configuration_bundle(site,scheduler=True))=={"shop.service","Caddyfile","shop-scheduler.service"}
def test_all(pkg,site):assert len(pkg.configuration_bundle(site,queue_workers=2,scheduler=True))==5
def test_user(pkg,site):assert "User=deploy" in pkg.configuration_bundle(site)["shop.service"]
def test_proxy(pkg,site):assert "reverse_proxy 127.0.0.1:8000" in pkg.configuration_bundle(site)["Caddyfile"]
def test_queue_command(pkg,site):assert "pyweb queue:work" in pkg.configuration_bundle(site,queue_workers=1)["shop-worker-1.service"]
def test_scheduler_command(pkg,site):assert "pyweb schedule:work" in pkg.configuration_bundle(site,scheduler=True)["shop-scheduler.service"]
@pytest.mark.parametrize("opts",[{"queue_workers":True},{"queue_workers":17}])
def test_invalid(pkg,site,opts):
    with pytest.raises(ValueError):pkg.configuration_bundle(site,**opts)
