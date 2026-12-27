import pytest
from pyweb.valet import Site,site_inventory,site_url

def test_inventory():
    sites=[Site("b.test",3000,False),Site("a.test",4000)]
    assert [r["domain"] for r in site_inventory(sites)]==["a.test","b.test"]
    assert site_url(sites,"a.test")=="https://a.test:8443"
    assert site_url(sites,"b.test",http_port=8888)=="http://b.test:8888"
    with pytest.raises(LookupError):site_url(sites,"unknown.test")
    with pytest.raises(ValueError):site_inventory(sites,https_port=4000)
