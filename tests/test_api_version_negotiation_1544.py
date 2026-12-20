import pytest
from pyweb.api_version_negotiation import negotiate_version
def test_versions():
    assert negotiate_version(None,["v1","v2"],default="v1")=="v1"
    assert negotiate_version("v2",["v1","v2"],default="v1")=="v2"
    with pytest.raises(ValueError): negotiate_version("v3",["v1"],default="v1")
    with pytest.raises(ValueError): negotiate_version(None,["v1"],default="v2")
    with pytest.raises(ValueError): negotiate_version(None,["bad"],default="bad")
