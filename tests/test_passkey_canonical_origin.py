import pytest
from pyweb.passkey_origin import validate_relying_party
from pyweb.passkey_install import PasskeySettings
from pyweb.passkeys import Passkeys

@pytest.mark.parametrize("rp,origin",[("localhost","http://localhost:8000"),("example.test","https://app.example.test"),("example.test","https://example.test:8443"),("xn--bcher-kva.test","https://xn--bcher-kva.test")])
def test_canonical_origins(rp,origin):
    assert validate_relying_party(rp,origin)==(rp,origin)
    assert PasskeySettings(rp,origin).origin==origin
    assert Passkeys(object(),rp,origin,backend=object()).origin==origin

@pytest.mark.parametrize("rp,origin",[("example.test","https://evil-example.test"),("example.test","https://example.test:443"),("example.test","https://example.test:0"),("example.test","https://example.test:99999"),("example.test","https://example.test:"),("example.test","https://example.test/"),("example.test","https://example.test?"),("example.test","https://example.test#"),("example.test","https://EXAMPLE.test"),("example.test","https://user@example.test"),("example.test","http://example.test"),("example.test"," https://example.test"),("a.-b.test","https://a.-b.test"),("a.b-.test","https://a.b-.test"),("a"*64+".test","https://"+"a"*64+".test")])
def test_invalid_configuration_fails_before_backend_initialization(rp,origin):
    with pytest.raises(ValueError):PasskeySettings(rp,origin)
    with pytest.raises(ValueError):Passkeys(object(),rp,origin,backend=object())

def test_management_flag_type():
    with pytest.raises(ValueError):PasskeySettings.from_env({"PYWEB_PASSKEY_MANAGEMENT":True})
