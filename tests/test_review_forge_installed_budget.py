import pytest
from pyweb.forge import Site
from pyweb.forge_workers import worker_unit_compare_installed

def test_installed_budget():
    site=Site("app","app.example.com","/srv/app","deploy")
    with pytest.raises(ValueError,match="budget"):
        worker_unit_compare_installed(site,{"a":"é"*131073})
