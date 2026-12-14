import pytest
from pyweb.forge import Site

def test_unprivileged_service_and_local_upstream():
    site=Site("demo","demo.example.org","/srv/demo/current","pyweb",port=8100,workers=4)
    unit=site.systemd()
    assert "User=pyweb" in unit and "--host 127.0.0.1 --port 8100 --workers 4" in unit
    assert "EnvironmentFile=/srv/demo/current/.env" in unit
    assert "reverse_proxy 127.0.0.1:8100" in site.caddy()

@pytest.mark.parametrize("change",[{"user":"root"},{"domain":"x.example\nimport evil"},{"root":"/srv/../etc"},{"port":80},{"workers":0}])
def test_reject_invalid_configuration(change):
    options=dict(name="demo",domain="demo.example.org",root="/srv/demo",user="pyweb")
    options.update(change)
    with pytest.raises(ValueError):Site(**options)
