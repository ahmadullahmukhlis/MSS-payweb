from itertools import repeat
import pytest
from pyweb.valet import Site, configuration, hosts_entries, write_configuration

site = Site("app.test", 9000)

def test_configuration_bounds():
    with pytest.raises(ValueError):
        configuration(repeat(site))

def test_hosts_bounds():
    with pytest.raises(ValueError):
        hosts_entries(repeat(site))

def test_empty_hosts():
    with pytest.raises(ValueError):
        hosts_entries([])

def test_duplicate_hosts():
    with pytest.raises(ValueError):
        hosts_entries([site, site])

def test_directory_required(tmp_path):
    path = tmp_path / "file"
    path.touch()
    with pytest.raises(NotADirectoryError):
        write_configuration(path, [site])
