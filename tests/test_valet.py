import pytest
from pyweb.valet import Site, configuration, hosts_entries, write_configuration

def test_loopback_proxy_and_hosts(tmp_path):
    sites = [Site('app.test', 8000), Site('api.test', 9000, https=False)]
    result = configuration(sites)
    assert 'https://app.test:8443' in result
    assert 'http://api.test:8080' in result
    assert 'bind 127.0.0.1' in result
    assert 'skip_install_trust' in result
    assert 'tls internal' in result
    assert 'reverse_proxy 127.0.0.1:9000' in result
    assert hosts_entries(sites) == '127.0.0.1 api.test\n127.0.0.1 app.test\n'
    assert write_configuration(tmp_path, sites).read_text() == result
    with pytest.raises(FileExistsError):
        write_configuration(tmp_path, sites)

def test_reject_invalid_domain_duplicates_and_loops():
    for name in ('example.org', 'bad.test\nadmin on', '-x.test'):
        with pytest.raises(ValueError):
            Site(name, 8000)
    with pytest.raises(ValueError):
        configuration([Site('a.test', 8443)])
    with pytest.raises(ValueError):
        configuration([Site('a.test',8000), Site('a.test',9000)])
