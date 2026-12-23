import pytest
from pyweb.forge import Site
@pytest.fixture
def s():return Site('demo','example.com','/srv/demo','deploy')

def test_with_workers(s):
    assert s.with_workers(4).workers==4

def test_with_port(s):
    assert s.with_port(9000).port==9000

def test_with_domain(s):
    assert s.with_domain('app.example.com').domain=='app.example.com'

def test_with_root(s):
    assert s.with_root('/srv/other').root=='/srv/other'

def test_service_name(s):
    assert s.service_name()=='demo.service'

def test_local_origin(s):
    assert s.local_origin()=='http://127.0.0.1:8000'

def test_files(s):
    assert set(s.files())=={'demo.service','demo.caddy'}

def test_config_digests(s):
    assert len(s.config_digests()['demo.service'])==64

def test_configuration_diff(s):
    assert s.configuration_diff(s.with_port(9000))['changed']==('demo.caddy','demo.service')

def test_verify_config(s):
    assert s.verify_config(s.config_digests())
