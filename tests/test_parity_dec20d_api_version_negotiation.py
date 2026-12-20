from itertools import repeat
import pytest
from pyweb.api_version_negotiation import negotiate_version,latest_version

def test_latest():
    assert latest_version(["v2","v10","v1"])=="v10"
    with pytest.raises(ValueError):negotiate_version(None,repeat("v1"),default="v1")
