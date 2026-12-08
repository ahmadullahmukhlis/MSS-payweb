import pytest
from pyweb.security_cors_credential_contract import credentialed_origins
def test_origins():
    assert credentialed_origins(["https://example.org","https://example.org"])==["https://example.org"]
    for value in ["*","http://example.org","https://example.org/path"]:
        with pytest.raises(ValueError):credentialed_origins([value])
