import pytest
from pyweb import octane_server as m
from unittest.mock import Mock
@pytest.fixture
def cfg():return m.ServerConfig()

def test_server_config_document(cfg):
    assert m.server_config_document(cfg)['port']==8000

def test_server_config_load(cfg):
    assert m.server_config_load({'port':9000}).port==9000

def test_server_config_env(cfg):
    assert m.server_config_env({'PYWEB_SERVER_PORT':'9001','SECRET':'ignore'}).port==9001

def test_server_config_override(cfg):
    assert m.server_config_override(cfg,workers=4).workers==4

def test_server_config_changes(cfg):
    assert m.server_config_changes(cfg,m.server_config_override(cfg,port=9000))['port']['after']==9000

def test_server_config_digest(cfg):
    assert len(m.server_config_digest(cfg))==64

def test_server_config_local(cfg):
    assert m.server_config_local(cfg)

def test_server_require_loopback(cfg):
    with pytest.raises(ValueError):m.server_require_loopback(m.ServerConfig(host='0.0.0.0'))

def test_server_capacity_report(cfg):
    assert m.server_capacity_report(cfg)['configured_concurrency']==2000

def test_serve_confirmed(cfg):
    runner=Mock(return_value='started');assert m.serve_confirmed('main:app',config=cfg,expected=m.server_config_digest(cfg),runner=runner)=='started'
