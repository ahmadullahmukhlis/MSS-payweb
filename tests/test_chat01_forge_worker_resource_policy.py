import pytest
from pyweb.forge import Site
from pyweb.forge_workers import services,worker_service_policy,worker_unit_plan_digest,worker_unit_plan_diff
def test_limits():
    site=Site("app","app.example.com","/srv/app","deploy")
    options=dict(memory_mb=512,cpu_percent=150,tasks_max=128,scheduler=True)
    units=services(site,**options)
    assert len(units)==2
    for unit in units.values():
        assert "MemoryMax=512M\n" in unit
        assert "CPUQuota=150%\n" in unit
        assert "TasksMax=128\n" in unit
    assert worker_service_policy(**options)["memory_mb"]==512
    assert worker_unit_plan_digest(site,**options)!=worker_unit_plan_digest(site)
    assert worker_unit_plan_diff(site,{},dict(memory_mb=512))["changed"]==("app-worker-1.service",)
@pytest.mark.parametrize("options",[{"memory_mb":True},{"memory_mb":63},{"cpu_percent":0},{"cpu_percent":3201},{"tasks_max":0}])
def test_bad_limits(options):
    with pytest.raises(ValueError):worker_service_policy(**options)
