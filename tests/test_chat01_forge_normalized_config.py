import pytest
from pyweb.forge import Site

def site():
    return Site("app","app.example.com","/srv/app","deploy")

@pytest.mark.parametrize("path",["/srv//app","/srv/./app","//srv/app"])
def test_root(path):
    with pytest.raises(ValueError):
        site().with_root(path)

def test_user():
    assert site().with_user("worker").user=="worker"
    with pytest.raises(ValueError):
        site().with_user("root")

def test_name():
    assert site().with_name("new-app").service_name()=="new-app.service"

def test_match():
    s=site()
    assert s.configuration_matches(s.config_digests())
    assert not s.with_port(9000).configuration_matches(s.config_digests())
