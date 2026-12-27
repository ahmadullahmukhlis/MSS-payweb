import pytest
from pyweb.forge import Site
from pyweb.forge_workers import services,worker_unit_inventory,worker_unit_select
def test_timing():
    site=Site("app","app.example.com","/srv/app","deploy")
    unit=next(iter(services(site,restart_seconds=7,stop_seconds=120).values()))
    assert "RestartSec=7" in unit and "TimeoutStopSec=120" in unit
    assert worker_unit_inventory(site,restart_seconds=7)
    with pytest.raises(ValueError):services(site,stop_seconds=0)
    with pytest.raises(ValueError):worker_unit_select(site,[[]])
