import pytest
from pyweb.forge import Site
from pyweb.forge_workers import services
def test_worker_unit_generation():
    site=Site("demo","demo.example.org","/srv/demo","deploy")
    result=services(site,workers=2,scheduler=True)
    assert set(result)=={"demo-worker-1.service","demo-worker-2.service","demo-scheduler.service"}
    assert "ExecStart=/srv/demo/.venv/bin/pyweb queue:work" in result["demo-worker-1.service"]
    assert "schedule:work" in result["demo-scheduler.service"]
    assert all("User=deploy" in s and "NoNewPrivileges=true" in s for s in result.values())
    with pytest.raises(ValueError):services(site,workers=True)
