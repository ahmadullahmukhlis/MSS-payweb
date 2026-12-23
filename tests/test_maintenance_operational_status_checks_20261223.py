import pytest
from pyweb.maintenance import Maintenance
@pytest.fixture
def m(tmp_path): return Maintenance(tmp_path)

def test_marker_exists(m):
    assert not m.marker_exists()

def test_status_code(m):
    m.down()
    assert m.status_code()==503

def test_available_at(m):
    from datetime import datetime,timezone
    assert m.available_at(datetime.now(timezone.utc))

def test_readiness_check(m):
    assert m.readiness_check()

def test_health_response(m):
    assert m.health_response().status_code==200

def test_require_down(m):
    with pytest.raises(RuntimeError): m.require_down()

def test_retry_deadline(m):
    from datetime import datetime,timezone,timedelta
    m.down(60)
    now=datetime.now(timezone.utc)
    assert m.retry_deadline(now=now)==now+timedelta(seconds=60)

def test_run_if_available(m):
    assert m.run_if_available(lambda x:x+1,1)==2

def test_run_if_down(m):
    m.down()
    assert m.run_if_down(lambda:1)==1

def test_status_report(m):
    assert m.status_report()=={'available':True,'marker_exists':False,'http_status':200,'retry_after':None}
