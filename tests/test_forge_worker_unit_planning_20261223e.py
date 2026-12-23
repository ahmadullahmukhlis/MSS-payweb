import pytest
from pyweb import forge_workers as m
from unittest.mock import Mock
@pytest.fixture
def site():
    s=Mock(spec=m.Site);s.name='demo';s.root='/srv/demo';s.user='app';return s

def test_worker_service_policy(site):
    assert m.worker_service_policy(workers=3)['workers']==3

def test_worker_unit_names(site):
    assert m.worker_unit_names(site,workers=2)==('demo-worker-1.service','demo-worker-2.service')

def test_worker_unit_inventory(site):
    assert len(m.worker_unit_inventory(site)['demo-worker-1.service']['sha256'])==64

def test_worker_unit_plan_digest(site):
    assert len(m.worker_unit_plan_digest(site))==64

def test_worker_unit_plan_diff(site):
    assert m.worker_unit_plan_diff(site,{'workers':1},{'workers':2})['added']==('demo-worker-2.service',)

def test_worker_unit_select(site):
    assert tuple(m.worker_unit_select(site,['demo-worker-1.service']))==('demo-worker-1.service',)

def test_worker_unit_require_digest(site):
    with pytest.raises(ValueError):m.worker_unit_require_digest(site,'bad')

def test_worker_unit_report(site):
    assert len(m.worker_unit_report(site,scheduler=True)['units'])==2

def test_worker_unit_require_budget(site):
    with pytest.raises(ValueError):m.worker_unit_require_budget(site,1,workers=2)

def test_worker_unit_compare_installed(site):
    assert m.worker_unit_compare_installed(site,m.services(site))['matching']==('demo-worker-1.service',)
