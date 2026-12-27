import pytest
from pyweb.frontend_asset_preload import asset_url

@pytest.mark.parametrize("base", ["/a/../b", "/a/./b", "/a//b", "/a b", "/%2e%2e", "/a;z", "/a\t", "/é", "/a,foo"])
def test_invalid_preload_base(base):
    with pytest.raises(ValueError):
        asset_url(base, "main.js")

@pytest.mark.parametrize("base,expected", [("/", "/main.js"), ("/build", "/build/main.js"), ("/assets/v1/", "/assets/v1/main.js")])
def test_valid_preload_base(base, expected):
    assert asset_url(base, "main.js") == expected
